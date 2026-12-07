from __future__ import annotations

import asyncio
import json
import time

import httpx
import websockets

from tests.conftest import PROJECTS, USERS

NGINX_ORIGIN = "http://127.0.0.1:8080"
NGINX_API = f"{NGINX_ORIGIN}/api/v1"
NGINX_WS = "ws://127.0.0.1:8080/api/v1"


def test_nginx_reverse_proxy_flutter_api_and_websocket_realtime() -> None:
    # 1. Flutter Web ana sayfasi (/) -> 200
    r_web = httpx.get(f"{NGINX_ORIGIN}/", timeout=10.0)
    assert r_web.status_code == 200
    assert "flutter" in r_web.text.lower()

    # 2. Nginx uzerinden /api/v1/health -> 200
    r_health = httpx.get(f"{NGINX_API}/health", timeout=10.0)
    assert r_health.status_code == 200
    assert r_health.json() == {"status": "ok", "db": True}

    # 3. Nginx uzerinden giris + WS bileti + ws://127.0.0.1:8080/api/v1/ws/projects/{id} anlik tasima <= 500 ms
    r_login_ma = httpx.post(
        f"{NGINX_API}/auth/login",
        json={"eposta": USERS["MA"]["eposta"], "parola": USERS["MA"]["parola"]},
        timeout=10.0,
    )
    assert r_login_ma.status_code == 200
    ma_h = {"Authorization": f"Bearer {r_login_ma.json()['access_token']}"}

    r_login_y1 = httpx.post(
        f"{NGINX_API}/auth/login",
        json={"eposta": USERS["Y1"]["eposta"], "parola": USERS["Y1"]["parola"]},
        timeout=10.0,
    )
    assert r_login_y1.status_code == 200
    y1_h = {"Authorization": f"Bearer {r_login_y1.json()['access_token']}"}

    project_id = PROJECTS["DESTEK"]
    r_card = httpx.post(
        f"{NGINX_API}/projects/{project_id}/cards",
        headers=ma_h,
        json={"baslik": "Nginx E2E WS Test Karti"},
        timeout=10.0,
    )
    assert r_card.status_code == 201
    card_id = r_card.json()["id"]
    version = r_card.json()["versiyon"]

    async def _run_ws() -> float:
        nonlocal version
        t_resp = httpx.post(f"{NGINX_API}/ws/ticket", headers=y1_h, timeout=10.0)
        assert t_resp.status_code == 200
        ticket = t_resp.json()["ticket"]

        ws_url = f"{NGINX_WS}/ws/projects/{project_id}?ticket={ticket}"
        async with websockets.connect(ws_url) as ws:
            conn_msg = json.loads(await asyncio.wait_for(ws.recv(), timeout=5.0))
            assert conn_msg["type"] == "connected"

            async with httpx.AsyncClient(timeout=10.0) as client:
                t0 = time.perf_counter()
                r_move = await client.post(
                    f"{NGINX_API}/cards/{card_id}/move",
                    headers=ma_h,
                    json={"hedef_durum": "Devam Ediyor", "expected_version": version},
                )
                assert r_move.status_code == 200, r_move.text
                version = r_move.json()["versiyon"]

                while True:
                    raw = await asyncio.wait_for(ws.recv(), timeout=2.0)
                    evt = json.loads(raw)
                    if evt.get("type") == "card_moved" and evt.get("card", {}).get("id") == card_id:
                        elapsed_ms = (time.perf_counter() - t0) * 1000.0
                        assert evt["card"]["durum"] == "Devam Ediyor"
                        return elapsed_ms

    try:
        latency_ms = asyncio.run(_run_ws())
        print(f"\n[NGINX-E2E-WS] ws://127.0.0.1:8080 uzerinden kart tasima gecikmesi: {latency_ms:.2f} ms")
        assert latency_ms <= 500.0
    finally:
        # Karti Yapilacak'a geri al ve sil
        httpx.post(
            f"{NGINX_API}/cards/{card_id}/move",
            headers=ma_h,
            json={"hedef_durum": "Yapilacak", "expected_version": version},
            timeout=10.0,
        )
        httpx.delete(f"{NGINX_API}/cards/{card_id}", headers=ma_h, timeout=10.0)
