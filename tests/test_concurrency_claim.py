from __future__ import annotations

import asyncio
import httpx

from tests.conftest import BASE_URL, PROJECTS, USERS, auth_headers, login


def test_concurrent_claim_ten_trials_iog08() -> None:
    y1_h = auth_headers(login("Y1")["access_token"])
    y2_h = auth_headers(login("Y2")["access_token"])
    created_ids: list[str] = []

    async def _run_all() -> None:
        async with httpx.AsyncClient(timeout=15.0) as client:
            for trial in range(1, 11):
                r_create = await client.post(
                    f"{BASE_URL}/projects/{PROJECTS['DESTEK']}/cards",
                    headers=y1_h,
                    json={"baslik": f"IOG-08 Eszamanli Ustlenme Testi #{trial}"},
                )
                assert r_create.status_code == 201
                card_id = r_create.json()["id"]
                created_ids.append(card_id)

                r1, r2 = await asyncio.gather(
                    client.post(f"{BASE_URL}/cards/{card_id}/claim", headers=y1_h),
                    client.post(f"{BASE_URL}/cards/{card_id}/claim", headers=y2_h),
                )

                codes = sorted([r1.status_code, r2.status_code])
                assert codes == [200, 409], f"Deneme {trial}: beklenen [200, 409], gelen {codes}"

                winner_resp = r1 if r1.status_code == 200 else r2
                loser_resp = r2 if r1.status_code == 200 else r1

                winner_id = winner_resp.json()["sorumlu_id"]
                winner_name = winner_resp.json()["sorumlu_ad"]
                assert winner_id in (USERS["Y1"]["id"], USERS["Y2"]["id"])

                loser_body = loser_resp.json()
                assert "Bu iş az önce alındı" in loser_body["message"]
                assert loser_body["sorumlu_ad"] == winner_name

                # Her iki oturum da ayni sorumluyu gorur
                c1 = await client.get(f"{BASE_URL}/cards/{card_id}", headers=y1_h)
                c2 = await client.get(f"{BASE_URL}/cards/{card_id}", headers=y2_h)
                assert c1.json()["sorumlu_id"] == winner_id
                assert c2.json()["sorumlu_id"] == winner_id

    try:
        asyncio.run(_run_all())
    finally:
        for cid in created_ids:
            httpx.delete(f"{BASE_URL}/cards/{cid}", headers=y1_h, timeout=10.0)
