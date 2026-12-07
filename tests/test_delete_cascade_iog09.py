from __future__ import annotations

import httpx

from tests.conftest import BASE_URL, PROJECTS, auth_headers, login, psql_admin


def test_delete_card_cascades_two_comments_and_three_subtasks_iog09() -> None:
    y1_h = auth_headers(login("Y1")["access_token"])

    r_card = httpx.post(
        f"{BASE_URL}/projects/{PROJECTS['DESTEK']}/cards",
        headers=y1_h,
        json={"baslik": "IOG-09 Cascade Silme Test Karti"},
        timeout=10.0,
    )
    assert r_card.status_code == 201
    card_id = r_card.json()["id"]

    # 3 alt gorev ekle
    for i in range(1, 4):
        rs = httpx.post(
            f"{BASE_URL}/cards/{card_id}/subtasks",
            headers=y1_h,
            json={"baslik": f"Alt gorev #{i}"},
            timeout=10.0,
        )
        assert rs.status_code == 201

    # 2 yorum ekle
    for i in range(1, 3):
        rc = httpx.post(
            f"{BASE_URL}/cards/{card_id}/comments",
            headers=y1_h,
            json={"icerik": f"Test yorumu #{i}"},
            timeout=10.0,
        )
        assert rc.status_code == 201

    # Silme oncesi 3 alt gorev + 2 yorum dogrula
    detail = httpx.get(f"{BASE_URL}/cards/{card_id}", headers=y1_h, timeout=10.0)
    assert detail.status_code == 200
    assert len(detail.json()["alt_gorevler"]) == 3
    assert len(detail.json()["yorumlar"]) == 2

    # Karti kalici sil
    r_del = httpx.delete(f"{BASE_URL}/cards/{card_id}", headers=y1_h, timeout=10.0)
    assert r_del.status_code == 200

    # Geride 0 kart, 0 alt gorev, 0 yorum kaldigini DB'den dogrula
    res = psql_admin(
        f"""
        SELECT (SELECT count(*) FROM gorev_karti WHERE id = '{card_id}')
             + (SELECT count(*) FROM alt_gorev WHERE kart_id = '{card_id}')
             + (SELECT count(*) FROM yorum WHERE kart_id = '{card_id}');
        """
    )
    assert res.returncode == 0
    assert res.stdout.strip() == "0"
