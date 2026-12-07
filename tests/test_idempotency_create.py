from __future__ import annotations

import uuid
import httpx

from tests.conftest import BASE_URL, PROJECTS, auth_headers, login, psql_admin


def test_idempotent_card_create_iog07() -> None:
    y1_h = auth_headers(login("Y1")["access_token"])
    req_id = str(uuid.uuid4())
    card_id: str | None = None

    try:
        payload = {
            "baslik": "IOG-07 Idempotent Kart Olusturma Testi",
            "not_metni": "Ayni client_request_id ile tekrarli gonderim testi.",
            "client_request_id": req_id,
        }
        r1 = httpx.post(f"{BASE_URL}/projects/{PROJECTS['DESTEK']}/cards", headers=y1_h, json=payload, timeout=10.0)
        assert r1.status_code == 201
        card_id = r1.json()["id"]

        r2 = httpx.post(f"{BASE_URL}/projects/{PROJECTS['DESTEK']}/cards", headers=y1_h, json=payload, timeout=10.0)
        assert r2.status_code == 200
        assert r2.json()["id"] == card_id

        r3 = httpx.post(f"{BASE_URL}/projects/{PROJECTS['DESTEK']}/cards", headers=y1_h, json=payload, timeout=10.0)
        assert r3.status_code == 200
        assert r3.json()["id"] == card_id

        res = psql_admin(f"SELECT count(*) FROM gorev_karti WHERE client_request_id = '{req_id}';")
        assert res.returncode == 0
        assert res.stdout.strip() == "1"
    finally:
        if card_id:
            httpx.delete(f"{BASE_URL}/cards/{card_id}", headers=y1_h, timeout=10.0)
