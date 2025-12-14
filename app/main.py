# app/main.py
import logging
import os
from datetime import datetime, timezone
from typing import Optional

import geoip2.database
from fastapi import APIRouter, Depends, FastAPI, Header, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, EmailStr, Field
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
# Import Keycloak Admin Service
from .services.keycloak_admin import keycloak_admin, is_approved_domain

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


# --- Registration & User Management Models ---
class UserRegistration(BaseModel):
    """Request model for user registration."""
    email: EmailStr
    password: str = Field(..., min_length=8, description="Password must be at least 8 characters")
    first_name: str = Field(..., min_length=1, max_length=100)
    last_name: str = Field(..., min_length=1, max_length=100)


class UserRegistrationResponse(BaseModel):
    """Response model for successful registration."""
    user_id: str
    email: str
    role: str
    requires_approval: bool
    message: str


class UserResponse(BaseModel):
    """Response model for user data."""
    id: str
    email: str
    firstName: Optional[str] = None
    lastName: Optional[str] = None
    enabled: bool
    emailVerified: bool
    createdTimestamp: Optional[int] = None
    roles: list[str] = []
    status: str


class UserApprovalResponse(BaseModel):
    """Response for user approval/rejection."""
    success: bool
    user_id: str
    action: str
    message: str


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


# --- USER REGISTRATION & MANAGEMENT ENDPOINTS ---


@api_router.post("/auth/register", response_model=UserRegistrationResponse, tags=["Auth"])
async def register_user(registration: UserRegistration):
    """
    Register a new user.

    - Users from approved domains (e.g., @supervity.ai) get instant access with 'user' role.
    - Users from other domains get 'pending' role and require admin approval.
    - All users receive an email verification link.

    This endpoint is public (defined in public.map.json).
    """
    try:
        result = await keycloak_admin.create_user(
            email=registration.email,
            password=registration.password,
            first_name=registration.first_name,
            last_name=registration.last_name,
            email_verified=False,
        )

        if result["requires_approval"]:
            message = (
                "Registration successful! Please check your email to verify your account. "
                "Your access is pending admin approval."
            )
        else:
            message = (
                "Registration successful! Please check your email to verify your account. "
                "Once verified, you'll have full access."
            )

        return UserRegistrationResponse(
            user_id=result["user_id"],
            email=result["email"],
            role=result["role"],
            requires_approval=result["requires_approval"],
            message=message,
        )
    except Exception as e:
        log.error(f"Registration failed: {e}")
        raise HTTPException(status_code=400, detail=str(e))


@api_router.get("/auth/pending-status", tags=["Auth"])
async def get_pending_status(user: dict = Depends(get_current_user)):
    """
    Check if the current user is pending approval.
    Returns the user's status and whether they need admin approval.
    """
    if not user:
        raise HTTPException(status_code=401, detail="Not authenticated")

    roles = user.get("realm_access", {}).get("roles", [])
    is_pending = "pending" in roles and "user" not in roles and "admin" not in roles

    return {
        "is_pending": is_pending,
        "roles": roles,
        "message": "Your account is awaiting admin approval." if is_pending else "Your account is active.",
    }


# --- ADMIN USER MANAGEMENT ENDPOINTS ---


@api_router.get("/admin/users", response_model=list[UserResponse], tags=["Admin"])
async def list_all_users(
    first: int = 0,
    max_results: int = 100,
    user: dict = Depends(get_current_user),
):
    """
    List all users with their roles and status.
    Requires 'admin' role.
    """
    try:
        users = await keycloak_admin.get_users_with_roles(first=first, max_results=max_results)
        return [
            UserResponse(
                id=u["id"],
                email=u.get("email", ""),
                firstName=u.get("firstName"),
                lastName=u.get("lastName"),
                enabled=u.get("enabled", True),
                emailVerified=u.get("emailVerified", False),
                createdTimestamp=u.get("createdTimestamp"),
                roles=u.get("roles", []),
                status=u.get("status", "unknown"),
            )
            for u in users
        ]
    except Exception as e:
        log.error(f"Failed to list users: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@api_router.get("/admin/users/pending", response_model=list[UserResponse], tags=["Admin"])
async def list_pending_users(user: dict = Depends(get_current_user)):
    """
    List all users with 'pending' role who are awaiting approval.
    Requires 'admin' role.
    """
    try:
        pending_users = await keycloak_admin.get_users_by_role("pending")

        # Enrich with role information
        result = []
        for u in pending_users:
            roles = await keycloak_admin.get_user_roles(u["id"])
            role_names = [r["name"] for r in roles]
            result.append(
                UserResponse(
                    id=u["id"],
                    email=u.get("email", ""),
                    firstName=u.get("firstName"),
                    lastName=u.get("lastName"),
                    enabled=u.get("enabled", True),
                    emailVerified=u.get("emailVerified", False),
                    createdTimestamp=u.get("createdTimestamp"),
                    roles=role_names,
                    status="pending",
                )
            )
        return result
    except Exception as e:
        log.error(f"Failed to list pending users: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@api_router.post("/admin/users/{user_id}/approve", response_model=UserApprovalResponse, tags=["Admin"])
async def approve_user(
    user_id: str,
    user: dict = Depends(get_current_user),
):
    """
    Approve a pending user by changing their role from 'pending' to 'user'.
    Requires 'admin' role.
    """
    try:
        await keycloak_admin.approve_user(user_id)
        return UserApprovalResponse(
            success=True,
            user_id=user_id,
            action="approved",
            message="User has been approved and now has full access.",
        )
    except Exception as e:
        log.error(f"Failed to approve user {user_id}: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@api_router.post("/admin/users/{user_id}/reject", response_model=UserApprovalResponse, tags=["Admin"])
async def reject_user(
    user_id: str,
    disable_only: bool = True,
    user: dict = Depends(get_current_user),
):
    """
    Reject a pending user. By default, disables their account.
    Set disable_only=false to permanently delete the user.
    Requires 'admin' role.
    """
    try:
        await keycloak_admin.reject_user(user_id, disable=disable_only)
        action = "disabled" if disable_only else "deleted"
        return UserApprovalResponse(
            success=True,
            user_id=user_id,
            action=action,
            message=f"User has been {action}.",
        )
    except Exception as e:
        log.error(f"Failed to reject user {user_id}: {e}")
        raise HTTPException(status_code=500, detail=str(e))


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
