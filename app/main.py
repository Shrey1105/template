# app/main.py
import asyncio
import base64
import json
import logging
import os
import uuid
from datetime import datetime, timezone

import geoip2.database
from fastapi import APIRouter, Depends, FastAPI, Header, Request, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from sqlalchemy.orm import Session

# Import models and schemas
from . import models, schemas
# Import the database dependency
from .core.database import get_db
# Import the logging setup function
from .core.logging_config import setup_logging
# Import storage
from .core.storage import StorageBackend, get_storage_dependency
# Import the authentication dependency and the authorization engine instance
from .security import authz_engine, get_current_user, verify_access
# Import Gemini Live API service
from .services.gemini_live import GeminiLiveConfig, GeminiLiveSession, gemini_manager

# --- Logger Initialization ---
# Get a logger for this module
log = logging.getLogger(__name__)

# --- Database Integration Completed ---
# The mock_db has been replaced with a real PostgreSQL database
# All data is now managed through SQLAlchemy ORM models
# To use Geofencing, you must download the free GeoLite2-Country.mmdb database from MaxMind's website
# and place it in the root directory of your project. Run: pip install geoip2
try:
    geoip_reader = geoip2.database.Reader("/app/app/GeoLite2-Country.mmdb")
except FileNotFoundError:
    geoip_reader = None
    log.warning("GeoLite2-Country.mmdb not found. Geofencing will default to 'US'.")


# --- Pydantic Models for Request Bodies ---
class PurchaseOrder(BaseModel):
    amount: int


class FileUpload(BaseModel):
    size: int


# --- App & Router Initialization ---
# Create the FastAPI app instance
app = FastAPI(title="AI Command Center API")


@app.on_event("startup")
async def startup_event():
    """
    Actions to take on application startup.
    """
    setup_logging()
    log.info("Application startup complete.")


base_path = os.getenv("BASE_PATH", "")
# The global 'verify_access' dependency is applied here. It will protect every
# endpoint on this router according to the rules in this file.
api_router = APIRouter(prefix=f"{base_path}/api", dependencies=[Depends(verify_access)])

# Add the CORS middleware to the main FastAPI app instance.
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # In production, restrict this to your frontend's domain
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# --- SIMPLE ENDPOINTS (Protected Automatically) ---
# These endpoints require no special code because their rules are simple
# and are handled by the global 'verify_access' dependency.


@api_router.get("/health", tags=["Health"])
def read_health():
    """Liveness probe. Public via public.map.json."""
    return {"status": "ok"}


@api_router.get("/test", tags=["Simple Scenarios"])
def read_test_data(user: dict = Depends(get_current_user)):
    """Requires any authenticated user."""
    return {"message": f"Hello, {user.get('preferred_username')}"}


@api_router.get("/admin/dashboard", tags=["Simple Scenarios"])
def get_admin_dashboard(user: dict = Depends(get_current_user)):
    """Requires the 'admin' role."""
    return {
        "message": f"Welcome to the admin dashboard, {user.get('preferred_username')}"
    }


# --- NEW DATABASE-DRIVEN ENDPOINTS ---


@api_router.post("/items/", response_model=schemas.Item, tags=["Items"])
def create_item(item: schemas.ItemCreate, db: Session = Depends(get_db)):
    """
    Create a new item in the database.
    This endpoint requires any authenticated user.
    """
    db_item = models.Item(name=item.name, description=item.description)
    db.add(db_item)
    db.commit()
    db.refresh(db_item)
    return db_item


@api_router.get("/items/", response_model=list[schemas.Item], tags=["Items"])
def list_items(skip: int = 0, limit: int = 100, db: Session = Depends(get_db)):
    """
    List all items from the database.
    This endpoint requires any authenticated user.
    """
    items = db.query(models.Item).offset(skip).limit(limit).all()
    return items


@api_router.get("/items/{item_id}", response_model=schemas.Item, tags=["Items"])
def get_item(item_id: int, db: Session = Depends(get_db)):
    """
    Get a specific item by ID.
    This endpoint requires any authenticated user.
    """
    item = db.query(models.Item).filter(models.Item.id == item_id).first()
    if item is None:
        from fastapi import HTTPException

        raise HTTPException(status_code=404, detail="Item not found")
    return item


# --- CONTEXT-AWARE ENDPOINTS (Require Manual Checks) ---
# These endpoints demonstrate the 3-step pattern for context-aware authorization:
# 1. Fetch data needed for the context from database
# 2. Build the 'context' dictionary
# 3. Call the engine manually: authz_engine.check(request, user, context)


# Example: Database-driven ownership check
@api_router.put("/items/{item_id}", tags=["Context Scenarios"])
def update_item(
    item_id: int,
    request: Request,
    user: dict = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """
    Update an item. This demonstrates context-aware authorization using database data.
    The authorization engine can check ownership or other business rules.
    """
    item = db.query(models.Item).filter(models.Item.id == item_id).first()
    if not item:
        from fastapi import HTTPException

        raise HTTPException(status_code=404, detail="Item not found")

    # Pass the database record to the authorization engine for context-aware decisions
    authz_engine.check(request, user, context={"resource": item})

    # If authorization passes, update the item
    item.name = f"Updated: {item.name}"
    db.commit()
    return {"status": "Item updated", "item": item}


# Additional context-aware examples (simplified for template clarity)
@api_router.get("/analytics/{region}", tags=["Context Scenarios"])
def get_analytics(
    region: str, request: Request, user: dict = Depends(get_current_user)
):
    """Path parameter authorization - engine automatically resolves {path.region}"""
    authz_engine.check(request, user)  # No custom context needed
    return {"region": region, "sales": 12345}


@api_router.get("/secure-asset", tags=["Context Scenarios"])
def get_secure_asset(
    request: Request,
    user: dict = Depends(get_current_user),
    x_forwarded_for: str | None = Header(None),
):
    """Geofencing example - authorization based on request origin"""
    country = "US"  # Default
    if geoip_reader and x_forwarded_for:
        try:
            country = geoip_reader.country(
                x_forwarded_for.split(",")[0]
            ).country.iso_code
        except geoip2.errors.AddressNotFoundError:
            country = "UNKNOWN"
    authz_engine.check(
        request, user, context={"environment": {"source_country": country}}
    )
    return {"asset": "Top Secret Data"}


# For additional context-aware scenarios, see the authorization documentation


import io

# --- FILE STORAGE ENDPOINTS ---
from fastapi import File, UploadFile
from fastapi.responses import Response, StreamingResponse


# IMPORTANT: List route MUST come before path-based routes to avoid catch-all matching
@api_router.get("/files/", tags=["Files"])
async def list_files(
    prefix: str = "",
    storage: StorageBackend = Depends(get_storage_dependency),
    user: dict = Depends(get_current_user),
):
    """List all files in storage, optionally filtered by prefix."""
    files = await storage.list_files(prefix)
    return {"files": files, "count": len(files)}


@api_router.post("/files/{file_path:path}", tags=["Files"])
async def upload_file(
    file_path: str,
    file: UploadFile = File(...),
    storage: StorageBackend = Depends(get_storage_dependency),
    user: dict = Depends(get_current_user),
):
    """
    Upload a file to storage.
    In development: stored locally in Docker volume
    In production: stored in Google Cloud Storage
    """
    contents = await file.read()
    url = await storage.upload(file_path, contents, content_type=file.content_type)
    return {"path": file_path, "url": url, "size": len(contents)}


@api_router.get("/files/{file_path:path}", tags=["Files"])
async def download_file(
    file_path: str,
    storage: StorageBackend = Depends(get_storage_dependency),
):
    """
    Download a file from storage.
    Note: This endpoint is public (defined in public.map.json) to allow file serving.
    """
    try:
        data = await storage.download(file_path)
        # Determine content type from extension
        import mimetypes

        content_type, _ = mimetypes.guess_type(file_path)
        return Response(
            content=data,
            media_type=content_type or "application/octet-stream",
            headers={
                "Content-Disposition": f"inline; filename={file_path.split('/')[-1]}"
            },
        )
    except FileNotFoundError:
        from fastapi import HTTPException

        raise HTTPException(status_code=404, detail="File not found")


@api_router.delete("/files/{file_path:path}", tags=["Files"])
async def delete_file(
    file_path: str,
    storage: StorageBackend = Depends(get_storage_dependency),
    user: dict = Depends(get_current_user),
):
    """Delete a file from storage."""
    deleted = await storage.delete(file_path)
    if not deleted:
        from fastapi import HTTPException

        raise HTTPException(status_code=404, detail="File not found")
    return {"deleted": file_path}


# Include the router in the main app
app.include_router(api_router)


# Import ticket tools for function calling
from .services.ticket_tools import ToolHandler


# --- GEMINI LIVE API WEBSOCKET ENDPOINT ---
@app.websocket(f"{base_path}/ws/voice")
async def voice_websocket(websocket: WebSocket):
    """
    WebSocket endpoint for real-time voice interaction with Gemini Live API.

    Protocol:
    - Client sends: {"type": "audio", "data": "<base64_encoded_pcm_audio>"}
    - Client sends: {"type": "text", "data": "<text_message>"}
    - Client sends: {"type": "config", "data": {...}}  (optional, for session config)
    - Server sends: {"type": "audio", "data": "<base64_encoded_pcm_audio>"}
    - Server sends: {"type": "text", "data": "<transcription>"}
    - Server sends: {"type": "status", "data": "connected|disconnected|error"}
    - Server sends: {"type": "interrupted", "data": null}
    - Server sends: {"type": "tool_call", "data": {"function": "...", "args": {...}, "result": {...}}}

    Audio Format:
    - Input: 16-bit PCM, 16kHz, mono
    - Output: 16-bit PCM, 24kHz, mono
    """
    await websocket.accept()
    session_id = str(uuid.uuid4())
    log.info(f"Voice WebSocket connected: {session_id}")

    # Create database session for tool calls
    from .core.database import SessionLocal
    db = SessionLocal()
    tool_handler = ToolHandler(db)

    # Audio output queue for sending to client
    audio_output_queue: asyncio.Queue = asyncio.Queue()

    # Callbacks for Gemini session
    def on_audio(data: bytes):
        """Handle audio data from Gemini."""
        try:
            audio_output_queue.put_nowait(data)
        except asyncio.QueueFull:
            log.warning("Audio output queue full, dropping audio chunk")

    def on_text(text: str):
        """Handle text transcription from Gemini."""
        asyncio.create_task(
            websocket.send_json({"type": "text", "data": text})
        )

    def on_interrupted():
        """Handle model interruption."""
        # Clear the audio queue when interrupted
        while not audio_output_queue.empty():
            try:
                audio_output_queue.get_nowait()
            except asyncio.QueueEmpty:
                break
        asyncio.create_task(
            websocket.send_json({"type": "interrupted", "data": None})
        )

    def on_tool_call(function_id: str, function_name: str, args: dict) -> dict:
        """Handle tool calls from Gemini."""
        log.info(f"Tool call: {function_name} with args: {args}")

        # Execute the tool
        result = tool_handler.handle_tool_call(function_name, args)

        # Send tool call info to client for display
        asyncio.create_task(
            websocket.send_json({
                "type": "tool_call",
                "data": {
                    "function": function_name,
                    "args": args,
                    "result": result,
                }
            })
        )

        return result

    # Create Gemini session with tool support
    gemini_session = await gemini_manager.create_session(
        session_id=session_id,
        on_audio=on_audio,
        on_text=on_text,
        on_interrupted=on_interrupted,
        on_tool_call=on_tool_call,
    )

    async def send_audio_to_client():
        """Task to send audio data to the WebSocket client."""
        try:
            while True:
                audio_data = await audio_output_queue.get()
                await websocket.send_json({
                    "type": "audio",
                    "data": base64.b64encode(audio_data).decode("utf-8")
                })
        except asyncio.CancelledError:
            pass
        except Exception as e:
            log.error(f"Error sending audio to client: {e}")

    send_task = None

    try:
        # Connect to Gemini
        connected = await gemini_session.connect()
        if not connected:
            await websocket.send_json({
                "type": "status",
                "data": "error",
                "message": "Failed to connect to Gemini Live API"
            })
            await websocket.close()
            return

        await websocket.send_json({"type": "status", "data": "connected"})

        # Start audio sending task
        send_task = asyncio.create_task(send_audio_to_client())

        # Main message loop
        while True:
            message = await websocket.receive_json()
            msg_type = message.get("type")
            msg_data = message.get("data")

            if msg_type == "audio":
                # Decode base64 audio and send to Gemini
                audio_bytes = base64.b64decode(msg_data)
                await gemini_session.send_audio(audio_bytes)

            elif msg_type == "text":
                # Send text message to Gemini
                await gemini_session.send_text(msg_data)

            elif msg_type == "ping":
                # Respond to ping for keepalive
                await websocket.send_json({"type": "pong"})

    except WebSocketDisconnect:
        log.info(f"Voice WebSocket disconnected: {session_id}")
    except Exception as e:
        log.error(f"Voice WebSocket error: {e}")
        try:
            await websocket.send_json({
                "type": "status",
                "data": "error",
                "message": str(e)
            })
        except Exception:
            pass
    finally:
        # Cleanup
        if send_task:
            send_task.cancel()
            try:
                await send_task
            except asyncio.CancelledError:
                pass
        await gemini_manager.close_session(session_id)
        db.close()
        log.info(f"Voice session cleaned up: {session_id}")
