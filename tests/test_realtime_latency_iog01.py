from __future__ import annotations

import asyncio
import json
import time

import httpx
import websockets

from tests.conftest import BASE_URL, PROJECTS, WS_BASE_URL, auth_headers, login


def test_realtime_ws_move_latency_20_trials_under_500ms_iog01() -> None:
    ma_token = login("MA")["access_token"]
    y1_token = login("Y1")["access_token"]
    ma_h = auth_headers(ma_token)
    y1_h = auth_headers(y1_token)
    project_id = PROJECTS["DESTEK"]

    r_card = httpx.post(
        f"{BASE_URL}/projects/{project_id}/cards",
        headers=ma_h,
        json={"baslik": "IOG-01 Realtime Gecikme Test Karti"},
        timeout=10.0,
    )
    assert r_card.status_code == 201
    card_id = r_card.json()["id"]
    version = r_card.json()["versiyon"]

    async def _run() -> list[float]:
        nonlocal version
        # Oturum 1: tek kullanimlik ?ticket=... ile baglanir (JWT URL'de tasinmaz)
        t_resp = httpx.post(f"{BASE_URL}/ws/ticket", headers=ma_h, timeout=10.0)
        assert t_resp.status_code == 200
        ticket = t_resp.json()["ticket"]

        ws1_url = f"{WS_BASE_URL}/ws/projects/{project_id}?ticket={ticket}"
        # Oturum 2: ilk mesaj {"type": "auth", "token": ...} ile baglanir
        ws2_url = f"{WS_BASE_URL}/ws/projects/{project_id}"

        latencies_ms: list[float] = []
        async with websockets.connect(ws1_url) as ws1, websockets.connect(ws2_url) as ws2:
            c1 = json.loads(await asyncio.wait_for(ws1.recv(), timeout=5.0))
            assert c1["type"] == "connected"

            await ws2.send(json.dumps({"type": "auth", "token": y1_token}))
            c2 = json.loads(await asyncio.wait_for(ws2.recv(), timeout=5.0))
            assert c2["type"] == "connected"

            async with httpx.AsyncClient(timeout=10.0) as client:
                for i in range(20):
                    target = "Devam Ediyor" if i % 2 == 0 else "Yapilacak"
                    t0 = time.perf_counter()
                    r_move = await client.post(
                        f"{BASE_URL}/cards/{card_id}/move",
                        headers=ma_h,
                        json={"hedef_durum": target, "expected_version": version},
                    )
                    assert r_move.status_code == 200, r_move.text
                    version = r_move.json()["versiyon"]

                    # Oturum 2'nin olayi almasi
                    while True:
                        raw = await asyncio.wait_for(ws2.recv(), timeout=2.0)
                        evt = json.loads(raw)
                        if evt.get("type") == "card_moved" and evt.get("card", {}).get("id") == card_id:
                            elapsed_ms = (time.perf_counter() - t0) * 1000.0
                            latencies_ms.append(elapsed_ms)
                            assert evt["card"]["durum"] == target
                            break

                    # Oturum 1'deki kuyrugu da bosalt
                    await asyncio.wait_for(ws1.recv(), timeout=2.0)

        return latencies_ms

    try:
        latencies = asyncio.run(_run())
        min_ms = min(latencies)
        avg_ms = sum(latencies) / len(latencies)
        max_ms = max(latencies)
        print(f"\n[IOG-01] 20/20 WS tasima gecikmesi: min={min_ms:.2f} ms, ort={avg_ms:.2f} ms, maks={max_ms:.2f} ms")
        assert len(latencies) == 20
        assert max_ms <= 500.0, f"IOG-01 hedefi (<= 500 ms) asildi: maks={max_ms:.2f} ms"
    finally:
        # Kart Yapilacak durumunda bitiyor (20. hamle i=19 -> Yapilacak); silinebilir
        httpx.delete(f"{BASE_URL}/cards/{card_id}", headers=ma_h, timeout=10.0)
