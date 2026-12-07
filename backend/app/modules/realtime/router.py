from __future__ import annotations

import asyncio
from fastapi import APIRouter, Depends, WebSocket, WebSocketDisconnect

from app.db import get_rls_conn
from app.deps import CurrentUser, authenticate_token, check_project_access, get_current_user
from app.errors import AppError
from app.modules.realtime.hub import hub

router = APIRouter(tags=["realtime"])


@router.post("/ws/ticket")
async def create_ws_ticket(user: CurrentUser = Depends(get_current_user)) -> dict:
    ticket = await hub.issue_ticket(user.id, user.rol, ttl_seconds=30)
    return {"ticket": ticket, "expires_in": 30}


@router.websocket("/ws/projects/{project_id}")
async def project_ws(websocket: WebSocket, project_id: str) -> None:
    await websocket.accept()
    user_id: str | None = None
    user_role: str | None = None

    ticket = websocket.query_params.get("ticket")
    if ticket:
        info = await hub.consume_ticket(ticket)
        if not info:
            await websocket.close(code=4001)
            return
        user_id = info["user_id"]
        user_role = info["user_role"]
    else:
        # JWT URL query string'de tasinmaz; ilk mesaj {"type": "auth", "token": "..."} beklenir
        try:
            first_msg = await asyncio.wait_for(websocket.receive_json(), timeout=10.0)
        except Exception:
            await websocket.close(code=4001)
            return
        if not isinstance(first_msg, dict) or first_msg.get("type") != "auth" or not first_msg.get("token"):
            await websocket.close(code=4001)
            return
        try:
            user = await authenticate_token(str(first_msg["token"]))
            user_id = user.id
            user_role = user.rol
        except AppError as exc:
            await websocket.close(code=4003 if exc.status_code == 403 else 4001)
            return

    # Proje var mi ve kullanici aktif mi kontrolu (RLS uzerinden)
    try:
        async with get_rls_conn(user_id, user_role) as conn:
            cur = await conn.execute("SELECT id FROM proje WHERE id = %s::uuid", (project_id,))
            if not await cur.fetchone():
                await websocket.close(code=4004)
                return
    except Exception:
        await websocket.close(code=4004)
        return

    await hub.connect(project_id, websocket)
    try:
        await websocket.send_json({"type": "connected", "project_id": project_id})
        while True:
            msg = await websocket.receive_text()
            if msg == "ping":
                await websocket.send_text("pong")
    except WebSocketDisconnect:
        pass
    finally:
        await hub.disconnect(project_id, websocket)
