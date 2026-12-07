from __future__ import annotations

import httpx

from tests.conftest import BASE_URL, PROJECTS, USERS, auth_headers, login, psql_app

MOBIL_CARD_ID = "30000000-0000-0000-0000-000000000010"


def test_unauthenticated_requests_return_401() -> None:
    for method, path in [
        ("GET", "/projects"),
        ("GET", f"/projects/{PROJECTS['MOBIL']}/cards"),
        ("GET", f"/projects/{PROJECTS['MOBIL']}/notes"),
        ("GET", "/notifications"),
        ("GET", "/search?q=demo"),
    ]:
        r = httpx.request(method, f"{BASE_URL}{path}", timeout=10.0)
        assert r.status_code == 401, f"{method} {path} -> {r.status_code}"


def test_viewer_can_read_cards_but_blocked_on_all_writes_and_notes() -> None:
    # Y3 (yazilimci3@ahsatech.local) Mobil Uygulama 2.0 projesinde Izleyici'dir
    y3_token = login("Y3")["access_token"]
    h = auth_headers(y3_token)

    # 1. Kart okuma OK
    r_read = httpx.get(f"{BASE_URL}/projects/{PROJECTS['MOBIL']}/cards", headers=h, timeout=10.0)
    assert r_read.status_code == 200
    assert len(r_read.json()["items"]) >= 2

    # 2. 4/4 yazma engeli: ekleme, tasima, arsivleme, silme -> 403
    r_create = httpx.post(
        f"{BASE_URL}/projects/{PROJECTS['MOBIL']}/cards",
        headers=h,
        json={"baslik": "Izleyici yetkisiz kart"},
        timeout=10.0,
    )
    assert r_create.status_code == 403

    r_move = httpx.post(
        f"{BASE_URL}/cards/{MOBIL_CARD_ID}/move",
        headers=h,
        json={"hedef_durum": "Devam Ediyor"},
        timeout=10.0,
    )
    assert r_move.status_code == 403

    r_archive = httpx.post(
        f"{BASE_URL}/cards/{MOBIL_CARD_ID}/archive",
        headers=h,
        timeout=10.0,
    )
    assert r_archive.status_code == 403

    r_delete = httpx.delete(
        f"{BASE_URL}/cards/{MOBIL_CARD_ID}",
        headers=h,
        timeout=10.0,
    )
    assert r_delete.status_code == 403

    # 3. Proje Notlari GET ve POST -> 403 (IOG-04)
    r_notes_get = httpx.get(
        f"{BASE_URL}/projects/{PROJECTS['MOBIL']}/notes",
        headers=h,
        timeout=10.0,
    )
    assert r_notes_get.status_code == 403

    r_notes_post = httpx.post(
        f"{BASE_URL}/projects/{PROJECTS['MOBIL']}/notes",
        headers=h,
        json={"anahtar": "Gizli", "bilgi": "Izleyici yazamaz"},
        timeout=10.0,
    )
    assert r_notes_post.status_code == 403


def test_passive_user_blocked_in_api_and_direct_db_rls_zero_rows() -> None:
    admin_h = auth_headers(login("MA")["access_token"])
    y3_old_token = login("Y3")["access_token"]
    y3_id = USERS["Y3"]["id"]

    try:
        # Y3'u pasif yap
        r_deact = httpx.post(
            f"{BASE_URL}/team/users/{y3_id}/deactivate",
            headers=admin_h,
            timeout=10.0,
        )
        assert r_deact.status_code == 200

        # Eski token ile API erisimi -> 401 veya 403
        r_api = httpx.get(f"{BASE_URL}/projects", headers=auth_headers(y3_old_token), timeout=10.0)
        assert r_api.status_code in (401, 403)

        # Pasif hesapla yeniden giris -> 403
        r_login = httpx.post(
            f"{BASE_URL}/auth/login",
            json={"eposta": USERS["Y3"]["eposta"], "parola": USERS["Y3"]["parola"]},
            timeout=10.0,
        )
        assert r_login.status_code == 403

        # Dogrudan DB RLS (gorevakis_app, NOBYPASSRLS) -> 0 satir
        sql = f"""
        SELECT set_config('app.current_user_id', '{y3_id}', false);
        SELECT (SELECT count(*) FROM kullanici)
             + (SELECT count(*) FROM proje)
             + (SELECT count(*) FROM gorev_karti)
             + (SELECT count(*) FROM proje_notu);
        """
        res = psql_app(sql)
        assert res.returncode == 0, res.stderr
        lines = [line.strip() for line in res.stdout.splitlines() if line.strip()]
        assert lines[-1] == "0", f"Pasif kullanici DB RLS 0 satir donmeliydi, donen: {lines}"
    finally:
        httpx.post(f"{BASE_URL}/team/users/{y3_id}/reactivate", headers=admin_h, timeout=10.0)
