from __future__ import annotations

import asyncio
from datetime import datetime, timedelta, timezone
import secrets
from typing import Any

from fastapi import WebSocket


class RealtimeHub:
    def __init__(self) -> None:
        self._rooms: dict[str, set[WebSocket]] = {}
        self._tickets: dict[str, dict[str, Any]] = {}
        self._lock = asyncio.Lock()

    async def issue_ticket(self, user_id: str, user_role: str, ttl_seconds: int = 30) -> str:
        ticket = secrets.token_urlsafe(32)
        expires_at = datetime.now(timezone.utc) + timedelta(seconds=ttl_seconds)
        async with self._lock:
            self._cleanup_expired_tickets_unlocked()
            self._tickets[ticket] = {
                "user_id": user_id,
                "user_role": user_role,
                "expires_at": expires_at,
            }
        return ticket

    async def consume_ticket(self, ticket: str) -> dict[str, Any] | None:
        async with self._lock:
            self._cleanup_expired_tickets_unlocked()
            info = self._tickets.pop(ticket, None)
            if not info:
                return None
            if info["expires_at"] < datetime.now(timezone.utc):
                return None
            return info

    def _cleanup_expired_tickets_unlocked(self) -> None:
        now = datetime.now(timezone.utc)
        expired = [k for k, v in self._tickets.items() if v["expires_at"] < now]
        for k in expired:
            self._tickets.pop(k, None)

    async def connect(self, project_id: str, ws: WebSocket) -> None:
        async with self._lock:
            self._rooms.setdefault(project_id, set()).add(ws)

    async def disconnect(self, project_id: str, ws: WebSocket) -> None:
        async with self._lock:
            room = self._rooms.get(project_id)
            if room:
                room.discard(ws)
                if not room:
                    self._rooms.pop(project_id, None)

    async def broadcast(self, project_id: str, event: dict[str, Any]) -> None:
        async with self._lock:
            targets = list(self._rooms.get(project_id, set()))
        if not targets:
            return
        payload = {
            **event,
            "project_id": project_id,
            "server_ts": datetime.now(timezone.utc).isoformat(),
        }
        dead: list[WebSocket] = []

        async def _send_one(ws: WebSocket) -> None:
            try:
                await ws.send_json(payload)
            except Exception:
                dead.append(ws)

        await asyncio.gather(*(_send_one(ws) for ws in targets), return_exceptions=True)
        if dead:
            async with self._lock:
                room = self._rooms.get(project_id)
                if room:
                    for ws in dead:
                        room.discard(ws)
                    if not room:
                        self._rooms.pop(project_id, None)


hub = RealtimeHub()
