# app/services/gemini_live.py
"""
Gemini Live API Service

This module provides real-time voice interaction capabilities using Google's
Gemini Live API. It handles WebSocket connections for bidirectional audio
streaming between clients and Gemini.

Key Features:
- Real-time audio streaming (16-bit PCM, 16kHz mono input / 24kHz output)
- Voice Activity Detection (VAD)
- Automatic interruption handling
- Session management
- Function calling for database operations
"""

import asyncio
import base64
import json
import logging
import os
from dataclasses import dataclass, field
from enum import Enum
from typing import Any, AsyncGenerator, Callable, Dict, List, Optional

from google import genai
from google.genai import types

from .ticket_tools import TOOL_DEFINITIONS

log = logging.getLogger(__name__)


class ConnectionState(Enum):
    """Represents the state of a Gemini Live connection."""

    DISCONNECTED = "disconnected"
    CONNECTING = "connecting"
    CONNECTED = "connected"
    ERROR = "error"


@dataclass
class GeminiLiveConfig:
    """Configuration for Gemini Live API sessions."""

    model: str = "gemini-2.5-flash-native-audio-preview-09-2025"
    system_instruction: str = (
        "You are a helpful and friendly AI voice assistant for a ticket management system. "
        "You can help users manage tickets, create new tickets, check ticket status, "
        "search for tickets, and view employee information. "
        "Speak naturally and conversationally. Keep responses concise and helpful. "
        "When performing actions like creating or updating tickets, confirm the action with the user. "
        "You have access to tools to interact with the database."
    )
    response_modalities: list = None
    voice_name: str = "Aoede"  # Options: Aoede, Charon, Fenrir, Kore, Puck
    enable_tools: bool = True
    tools: list = None

    def __post_init__(self):
        if self.response_modalities is None:
            self.response_modalities = ["AUDIO"]
        if self.tools is None and self.enable_tools:
            self.tools = TOOL_DEFINITIONS


class GeminiLiveSession:
    """
    Manages a single Gemini Live API session.

    This class handles the connection lifecycle, audio streaming,
    and message handling for real-time voice interactions.
    """

    def __init__(
        self,
        config: Optional[GeminiLiveConfig] = None,
        on_audio: Optional[Callable[[bytes], None]] = None,
        on_text: Optional[Callable[[str], None]] = None,
        on_interrupted: Optional[Callable[[], None]] = None,
        on_tool_call: Optional[Callable[[str, str, Dict[str, Any]], Dict[str, Any]]] = None,
    ):
        """
        Initialize a Gemini Live session.

        Args:
            config: Session configuration
            on_audio: Callback for audio data from Gemini
            on_text: Callback for text transcriptions
            on_interrupted: Callback when user interrupts the model
            on_tool_call: Callback for handling tool calls (function_id, function_name, args) -> result
        """
        self.config = config or GeminiLiveConfig()
        self.on_audio = on_audio
        self.on_text = on_text
        self.on_interrupted = on_interrupted
        self.on_tool_call = on_tool_call

        self._client: Optional[genai.Client] = None
        self._session = None
        self._session_context = None
        self._state = ConnectionState.DISCONNECTED
        self._receive_task: Optional[asyncio.Task] = None
        self._audio_queue: asyncio.Queue = asyncio.Queue()

    @property
    def state(self) -> ConnectionState:
        """Get the current connection state."""
        return self._state

    @property
    def is_connected(self) -> bool:
        """Check if the session is connected."""
        return self._state == ConnectionState.CONNECTED

    async def connect(self) -> bool:
        """
        Establish connection to Gemini Live API.

        Returns:
            True if connection successful, False otherwise
        """
        if self._state == ConnectionState.CONNECTED:
            log.warning("Session already connected")
            return True

        self._state = ConnectionState.CONNECTING

        try:
            # Initialize the Gemini client
            api_key = os.getenv("GEMINI_API_KEY")
            if not api_key:
                raise ValueError("GEMINI_API_KEY environment variable not set")

            self._client = genai.Client(api_key=api_key)

            # Build the configuration
            live_config = {
                "response_modalities": self.config.response_modalities,
                "system_instruction": self.config.system_instruction,
                "speech_config": {
                    "voice_config": {"prebuilt_voice_config": {"voice_name": self.config.voice_name}}
                },
            }

            # Add tools if enabled
            if self.config.enable_tools and self.config.tools:
                live_config["tools"] = self.config.tools
                log.info("Tools enabled for this session")

            # Connect to the Live API - properly handle async context manager
            self._session_context = self._client.aio.live.connect(
                model=self.config.model, config=live_config
            )
            self._session = await self._session_context.__aenter__()

            self._state = ConnectionState.CONNECTED
            log.info(f"Connected to Gemini Live API with model: {self.config.model}")

            # Start the receive loop
            self._receive_task = asyncio.create_task(self._receive_loop())

            return True

        except Exception as e:
            self._state = ConnectionState.ERROR
            log.error(f"Failed to connect to Gemini Live API: {e}")
            import traceback
            traceback.print_exc()
            return False

    async def disconnect(self):
        """Close the Gemini Live session."""
        if self._receive_task:
            self._receive_task.cancel()
            try:
                await self._receive_task
            except asyncio.CancelledError:
                pass
            self._receive_task = None

        if self._session_context:
            try:
                await self._session_context.__aexit__(None, None, None)
            except Exception as e:
                log.warning(f"Error closing session: {e}")
            self._session = None
            self._session_context = None

        self._state = ConnectionState.DISCONNECTED
        log.info("Disconnected from Gemini Live API")

    async def send_audio(self, audio_data: bytes):
        """
        Send audio data to Gemini.

        Args:
            audio_data: Raw PCM audio bytes (16-bit, 16kHz, mono)
        """
        if not self.is_connected or not self._session:
            log.warning("Cannot send audio: not connected")
            return

        try:
            await self._session.send_realtime_input(
                audio={"data": audio_data, "mime_type": "audio/pcm"}
            )
        except Exception as e:
            log.error(f"Error sending audio: {e}")

    async def send_text(self, text: str):
        """
        Send text input to Gemini.

        Args:
            text: Text message to send
        """
        if not self.is_connected or not self._session:
            log.warning("Cannot send text: not connected")
            return

        try:
            await self._session.send_client_content(
                turns=[{"role": "user", "parts": [{"text": text}]}]
            )
        except Exception as e:
            log.error(f"Error sending text: {e}")

    async def _receive_loop(self):
        """Background task to receive responses from Gemini."""
        try:
            while self.is_connected and self._session:
                turn = self._session.receive()
                async for response in turn:
                    await self._handle_response(response)

        except asyncio.CancelledError:
            log.debug("Receive loop cancelled")
        except Exception as e:
            log.error(f"Error in receive loop: {e}")
            self._state = ConnectionState.ERROR

    async def _handle_response(self, response):
        """Process a response from Gemini."""
        try:
            # Handle server content (model responses)
            if response.server_content:
                content = response.server_content

                # Check for interruption
                if content.interrupted:
                    log.debug("Model was interrupted")
                    if self.on_interrupted:
                        self.on_interrupted()
                    return

                # Handle model turn (audio/text response)
                if content.model_turn:
                    for part in content.model_turn.parts:
                        # Handle audio data
                        if part.inline_data and isinstance(part.inline_data.data, bytes):
                            if self.on_audio:
                                self.on_audio(part.inline_data.data)

                        # Handle text
                        if hasattr(part, "text") and part.text:
                            if self.on_text:
                                self.on_text(part.text)

            # Handle tool calls
            if response.tool_call:
                log.info(f"Tool call received: {response.tool_call}")
                await self._handle_tool_call(response.tool_call)

        except Exception as e:
            log.error(f"Error handling response: {e}")

    async def _handle_tool_call(self, tool_call):
        """Handle tool calls from Gemini and send responses."""
        if not tool_call.function_calls:
            return

        function_responses = []

        for fc in tool_call.function_calls:
            log.info(f"Processing function call: {fc.name} with args: {fc.args}")

            # Call the tool handler if available
            if self.on_tool_call:
                try:
                    result = self.on_tool_call(fc.id, fc.name, fc.args or {})
                except Exception as e:
                    log.error(f"Tool handler error: {e}")
                    result = {"error": str(e), "success": False}
            else:
                result = {"error": "No tool handler configured", "success": False}

            # Build the function response
            function_response = types.FunctionResponse(
                id=fc.id,
                name=fc.name,
                response=result,
            )
            function_responses.append(function_response)

        # Send tool responses back to Gemini
        if function_responses and self._session:
            try:
                await self._session.send_tool_response(function_responses=function_responses)
                log.info(f"Sent {len(function_responses)} tool responses")
            except Exception as e:
                log.error(f"Error sending tool response: {e}")


class GeminiLiveManager:
    """
    Manages multiple Gemini Live sessions.

    This is useful for handling multiple concurrent WebSocket connections,
    each with their own Gemini session.
    """

    def __init__(self):
        self._sessions: dict[str, GeminiLiveSession] = {}
        self._lock = asyncio.Lock()

    async def create_session(
        self,
        session_id: str,
        config: Optional[GeminiLiveConfig] = None,
        on_audio: Optional[Callable[[bytes], None]] = None,
        on_text: Optional[Callable[[str], None]] = None,
        on_interrupted: Optional[Callable[[], None]] = None,
        on_tool_call: Optional[Callable[[str, str, Dict[str, Any]], Dict[str, Any]]] = None,
    ) -> GeminiLiveSession:
        """
        Create a new Gemini Live session.

        Args:
            session_id: Unique identifier for the session
            config: Session configuration
            on_audio: Callback for audio data
            on_text: Callback for text data
            on_interrupted: Callback for interruptions
            on_tool_call: Callback for tool calls

        Returns:
            The created GeminiLiveSession
        """
        async with self._lock:
            if session_id in self._sessions:
                await self.close_session(session_id)

            session = GeminiLiveSession(
                config=config,
                on_audio=on_audio,
                on_text=on_text,
                on_interrupted=on_interrupted,
                on_tool_call=on_tool_call,
            )
            self._sessions[session_id] = session
            return session

    async def get_session(self, session_id: str) -> Optional[GeminiLiveSession]:
        """Get an existing session by ID."""
        return self._sessions.get(session_id)

    async def close_session(self, session_id: str):
        """Close and remove a session."""
        async with self._lock:
            if session_id in self._sessions:
                session = self._sessions[session_id]
                await session.disconnect()
                del self._sessions[session_id]
                log.info(f"Closed session: {session_id}")

    async def close_all_sessions(self):
        """Close all active sessions."""
        async with self._lock:
            for session_id in list(self._sessions.keys()):
                await self._sessions[session_id].disconnect()
            self._sessions.clear()
            log.info("Closed all sessions")

    @property
    def active_session_count(self) -> int:
        """Get the number of active sessions."""
        return len(self._sessions)


# Global manager instance
gemini_manager = GeminiLiveManager()
