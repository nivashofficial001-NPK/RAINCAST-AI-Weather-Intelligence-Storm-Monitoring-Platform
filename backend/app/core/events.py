"""Lightweight in-process Server-Sent Events (SSE) broadcaster."""

import asyncio
import json
from collections.abc import AsyncGenerator
from typing import Any

from app.core.time_utils import utc_now


class EventBroadcaster:
    """Publish backend data-refresh notifications to connected SSE clients."""

    def __init__(self):
        self._subscribers: set[asyncio.Queue[dict[str, Any]]] = set()

    def subscribe(self) -> asyncio.Queue[dict[str, Any]]:
        queue: asyncio.Queue[dict[str, Any]] = asyncio.Queue(maxsize=32)
        self._subscribers.add(queue)
        return queue

    def unsubscribe(self, queue: asyncio.Queue[dict[str, Any]]) -> None:
        self._subscribers.discard(queue)

    def publish(self, event_type: str, payload: dict[str, Any] | None = None) -> None:
        message = {
            "event": event_type,
            "timestamp": utc_now().isoformat(),
            "payload": payload or {},
        }
        stale: list[asyncio.Queue[dict[str, Any]]] = []
        for queue in list(self._subscribers):
            try:
                queue.put_nowait(message)
            except asyncio.QueueFull:
                stale.append(queue)
        for q in stale:
            self._subscribers.discard(q)

    async def stream(self, heartbeat_seconds: int = 25) -> AsyncGenerator[str, None]:
        queue = self.subscribe()
        try:
            yield f"event: connected\ndata: {json.dumps({'timestamp': utc_now().isoformat()})}\n\n"
            while True:
                try:
                    msg = await asyncio.wait_for(queue.get(), timeout=heartbeat_seconds)
                    yield f"event: {msg['event']}\ndata: {json.dumps(msg)}\n\n"
                except TimeoutError:
                    yield f": heartbeat {utc_now().isoformat()}\n\n"
        finally:
            self.unsubscribe(queue)


broadcaster = EventBroadcaster()
