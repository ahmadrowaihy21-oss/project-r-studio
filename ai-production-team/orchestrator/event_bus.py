"""Thread-safe Event Bus with persistent audit trail and SSE subscribers."""
from __future__ import annotations

import queue
import threading
from datetime import datetime, timezone
from typing import Any, Callable


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


class EventBus:
    def __init__(self, persist_fn: Callable[[dict[str, Any]], None] | None = None) -> None:
        self._lock = threading.RLock()
        self._subscribers: list[queue.Queue[dict[str, Any]]] = []
        self._recent: list[dict[str, Any]] = []
        self._persist_fn = persist_fn

    def publish(self, event_type: str, payload: dict[str, Any], project_id: str | None = None, task_id: str | None = None, agent_id: str | None = None) -> dict[str, Any]:
        event = {
            "event_type": event_type,
            "project_id": project_id,
            "task_id": task_id,
            "agent_id": agent_id,
            "payload": payload,
            "timestamp": utc_now(),
        }
        if self._persist_fn:
            try:
                self._persist_fn(event)
            except Exception:
                pass
        with self._lock:
            self._recent.append(event)
            if len(self._recent) > 300:
                self._recent = self._recent[-300:]
            dead: list[queue.Queue[dict[str, Any]]] = []
            for q in self._subscribers:
                try:
                    q.put_nowait(event)
                except queue.Full:
                    dead.append(q)
            for q in dead:
                self._subscribers.remove(q)
        return event

    def subscribe(self) -> queue.Queue[dict[str, Any]]:
        q: queue.Queue[dict[str, Any]] = queue.Queue(maxsize=200)
        with self._lock:
            self._subscribers.append(q)
        return q

    def unsubscribe(self, q: queue.Queue[dict[str, Any]]) -> None:
        with self._lock:
            if q in self._subscribers:
                self._subscribers.remove(q)

    def recent(self, limit: int = 100) -> list[dict[str, Any]]:
        with self._lock:
            return list(self._recent[-limit:])
