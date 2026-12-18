"""Chat over Server-Sent Events.

Each request carries the visitor's API key in the X-Provider-Key header. The key
builds the SDK client for that request only: it is never logged, written to disk,
put in os.environ or kept on the stored conversation (the agent's client is set
back to None when the turn ends). Conversations (the agent with its message
history) live in memory under a random id and expire after an hour idle.

The agents are synchronous, so a turn runs in a worker thread; its on_tool_call
callback feeds the event stream, so tool calls show up as they happen.
"""

from __future__ import annotations

import asyncio
import json
import logging
import os
import threading
import time
import uuid
from collections import OrderedDict
from dataclasses import dataclass, field
from types import SimpleNamespace
from typing import Any, Literal

from fastapi import APIRouter, Header, HTTPException, Request
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, Field

from .. import settings
from ..agent import PROVIDER_KEYS, ToolCall, TurnResult, make_copilot
from ..errors import REQUEST_TIMEOUT_S, explain_error
from .views import ENGINES

log = logging.getLogger("csm_copilot.chat")

MAX_RUNNING_CHATS = 8
BUSY_HINT = "Copilot is busy right now. Try again in a moment."
LABELS = {e["id"]: e["label"] for e in ENGINES} | {"fake": "Fake engine"}


def fake_enabled() -> bool:
    return os.environ.get("CSM_COPILOT_FAKE_ENGINE", "").strip() == "1"


def engines() -> list[dict]:
    extra = [{"id": "fake", "label": "Fake engine (test only)", "key_help": ""}] if fake_enabled() else []
    return ENGINES + extra


class FakeCopilot:
    """Test-only engine (CSM_COPILOT_FAKE_ENGINE=1): one tool call, one cited answer, no network."""

    provider, model = "fake", "fake-engine"

    def __init__(self, client: Any = None, **_: Any) -> None:
        self.client = client
        self.on_tool_call = None

    def ask(self, question: str) -> TurnResult:
        self.on_tool_call("get_portfolio_risk", {})
        return TurnResult(text="**Bottom line:** 5 accounts at risk. [T-5101]",
                          tool_calls=[ToolCall("get_portfolio_risk", {}, False)], input_tokens=1, output_tokens=1)


# --------------------------------------------------------------------------- conversations
@dataclass
class Conversation:
    id: str
    provider: str
    depth: str
    copilot: Any = None
    last_used: float = field(default_factory=time.monotonic)


class ConversationStore:
    def __init__(self, ttl_s: int = 3600, max_items: int = 500) -> None:
        self.ttl_s, self.max_items = ttl_s, max_items
        self._items: OrderedDict[str, Conversation] = OrderedDict()
        self._lock = threading.Lock()

    def purge(self) -> None:
        now = time.monotonic()
        with self._lock:
            for cid in [cid for cid, c in self._items.items() if now - c.last_used >= self.ttl_s]:
                del self._items[cid]

    def get(self, cid: str | None) -> Conversation | None:
        self.purge()
        with self._lock:
            conv = self._items.get(cid) if cid else None
            if conv:
                conv.last_used = time.monotonic()
                self._items.move_to_end(cid)
            return conv

    def create(self, provider: str, depth: str) -> Conversation:
        self.purge()
        with self._lock:
            while len(self._items) >= self.max_items:
                self._items.popitem(last=False)
            conv = Conversation(id=uuid.uuid4().hex, provider=provider, depth=depth)
            self._items[conv.id] = conv
            return conv


# --------------------------------------------------------------------------- keys and clients
def resolve_key(provider: str, header_key: str | None, hosted: bool) -> str | None:
    """The visitor's header key; locally (not hosted) fall back to the environment or a saved key, like the CLI."""
    if header_key and header_key.strip():
        return header_key.strip()
    if hosted:
        return None
    env = next((os.environ[k] for k in PROVIDER_KEYS.get(provider, ()) if os.environ.get(k)), None)
    return env or settings.load_keys().get(provider)


def build_client(provider: str, api_key: str) -> Any:
    if provider == "claude":
        import anthropic

        return anthropic.Anthropic(api_key=api_key, timeout=REQUEST_TIMEOUT_S, max_retries=2)
    if provider == "gemini":
        from google import genai
        from google.genai import types

        return genai.Client(api_key=api_key, http_options=types.HttpOptions(timeout=REQUEST_TIMEOUT_S * 1000))
    if provider == "openai":
        from openai import OpenAI

        return OpenAI(api_key=api_key, timeout=REQUEST_TIMEOUT_S, max_retries=2)
    return SimpleNamespace(api_key=api_key)  # fake engine


def _new_copilot(provider: str, depth: str, client: Any, book: Any) -> Any:
    if provider == "fake":
        return FakeCopilot(client=client)
    return make_copilot(provider, depth=depth, client=client, book=book)


# --------------------------------------------------------------------------- the endpoint
class ChatRequest(BaseModel):
    message: str = Field(min_length=1, max_length=4000)
    provider: Literal["claude", "gemini", "openai", "fake"] = "claude"
    depth: Literal["fast", "thorough"] = "fast"
    conversation_id: str | None = None


def sse(event: str, data: dict) -> str:
    return f"event: {event}\ndata: {json.dumps(data)}\n\n"


router = APIRouter()


@router.post("/api/chat")
async def chat(body: ChatRequest, request: Request, x_provider_key: str | None = Header(None)) -> StreamingResponse:
    if body.provider == "fake" and not fake_enabled():
        raise HTTPException(422, "Unknown engine 'fake'")
    state = request.app.state
    hosted = state.hosted()
    label = LABELS[body.provider]
    key = resolve_key(body.provider, x_provider_key, hosted)

    conv = state.conversations.get(body.conversation_id)
    new_conversation = conv is None or (conv.provider, conv.depth) != (body.provider, body.depth)
    if new_conversation:
        conv = state.conversations.create(body.provider, body.depth)

    async def stream():
        done = sse("done", {"conversation_id": conv.id, "new_conversation": new_conversation})
        if not key:
            yield sse("error", {"hint": f"Add your {label} API key to chat.", "detail": ""})
            yield done
            return
        slots: threading.Semaphore = state.chat_slots
        if not slots.acquire(blocking=False):
            yield sse("error", {"hint": BUSY_HINT, "detail": ""})
            yield done
            return
        try:
            loop = asyncio.get_running_loop()
            queue: asyncio.Queue = asyncio.Queue()
            end = object()

            def on_tool(name: str, args: dict) -> None:
                loop.call_soon_threadsafe(queue.put_nowait, sse("tool_call", {"name": name, "args": args}))

            def turn() -> TurnResult:
                try:
                    client = build_client(body.provider, key)
                    if conv.copilot is None:
                        conv.copilot = _new_copilot(body.provider, body.depth, client, state.book)
                    else:
                        conv.copilot.client = client
                    conv.copilot.on_tool_call = on_tool
                    return conv.copilot.ask(body.message)
                finally:
                    if conv.copilot is not None:  # the stored conversation never keeps the key
                        conv.copilot.client = None
                        conv.copilot.on_tool_call = None
                    loop.call_soon_threadsafe(queue.put_nowait, end)

            task = asyncio.ensure_future(asyncio.to_thread(turn))
            while (item := await queue.get()) is not end:
                yield item
            try:
                result = await task
            except Exception as e:  # noqa: BLE001 - every provider error becomes a readable message
                log.exception("Chat turn failed (engine=%s)", body.provider)
                conv.copilot = None  # a half-finished turn can't be resumed; history restarts on the next message
                yield sse("error", explain_error(e, label, hosted))
            else:
                yield sse("answer", {"text": result.text, "model": getattr(conv.copilot, "model", ""),
                                     "input_tokens": result.input_tokens, "output_tokens": result.output_tokens})
        finally:
            slots.release()
        yield done

    return StreamingResponse(stream(), media_type="text/event-stream",
                             headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"})
