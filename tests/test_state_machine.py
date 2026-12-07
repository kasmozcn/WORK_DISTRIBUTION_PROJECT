from __future__ import annotations

import httpx

from tests.conftest import BASE_URL, auth_headers, cleanup_project_admin, login


def test_state_machine_allowed_forbidden_optimistic_lock_and_archived_project() -> None:
    admin_h = auth_headers(login("MA")["access_token"])

    # Izole gecici proje olustur
    r_proj = httpx.post(
        f"{BASE_URL}/projects",
        headers=admin_h,
        json={"baslik": "Test Durum Makinesi Projesi", "amac_konu": "FAZ 2 otomatik test"},
        timeout=10.0,
    )
    assert r_proj.status_code == 201
    proj_id = r_proj.json()["id"]

    try:
        # 1. Olusturuldu -> Yapilacak (add-to-board)
        r_card = httpx.post(
            f"{BASE_URL}/projects/{proj_id}/cards",
            headers=admin_h,
            json={"baslik": "Durum testi karti", "add_to_board": False},
            timeout=10.0,
        )
        assert r_card.status_code == 201
        card = r_card.json()
        card_id = card["id"]
        assert card["durum"] == "Olusturuldu"
        assert card["sutun"] is None

        r_add = httpx.post(f"{BASE_URL}/cards/{card_id}/add-to-board", headers=admin_h, timeout=10.0)
        assert r_add.status_code == 200
        card = r_add.json()
        assert card["durum"] == "Yapilacak"
        assert card["sutun"] == "Yapilacak"
        v_yapilacak = card["versiyon"]

        # 2. Yasakli gecis: Yapilacak -> Tamamlandi (409 + Turkce mesaj)
        r_forbid = httpx.post(
            f"{BASE_URL}/cards/{card_id}/move",
            headers=admin_h,
            json={"hedef_durum": "Tamamlandi", "expected_version": v_yapilacak},
            timeout=10.0,
        )
        assert r_forbid.status_code == 409
        assert "Kart önce Devam Ediyor sütununa taşınmalı" in r_forbid.json()["message"]

        # 3. Izinli gecis: Yapilacak -> Devam Ediyor
        r_m1 = httpx.post(
            f"{BASE_URL}/cards/{card_id}/move",
            headers=admin_h,
            json={"hedef_durum": "Devam Ediyor", "expected_version": v_yapilacak},
            timeout=10.0,
        )
        assert r_m1.status_code == 200
        card = r_m1.json()
        assert card["durum"] == "Devam Ediyor"
        v_devam = card["versiyon"]
        assert v_devam == v_yapilacak + 1

        # 4. Optimistic locking: eski expected_version -> 409 + guncel kart konumu
        r_stale = httpx.post(
            f"{BASE_URL}/cards/{card_id}/move",
            headers=admin_h,
            json={"hedef_durum": "Tamamlandi", "expected_version": v_yapilacak},
            timeout=10.0,
        )
        assert r_stale.status_code == 409
        body_stale = r_stale.json()
        assert body_stale["current_card"]["durum"] == "Devam Ediyor"
        assert body_stale["current_card"]["versiyon"] == v_devam

        # 5. Devam Ediyor fiziksel DELETE -> 409
        r_del_devam = httpx.delete(f"{BASE_URL}/cards/{card_id}", headers=admin_h, timeout=10.0)
        assert r_del_devam.status_code == 409
        assert "önce arşivlenmelidir" in r_del_devam.json()["message"]

        # 6. Devam Ediyor -> Tamamlandi
        r_m2 = httpx.post(
            f"{BASE_URL}/cards/{card_id}/move",
            headers=admin_h,
            json={"hedef_durum": "Tamamlandi", "expected_version": v_devam},
            timeout=10.0,
        )
        assert r_m2.status_code == 200
        assert r_m2.json()["durum"] == "Tamamlandi"

        # 7. Tamamlandi fiziksel DELETE -> 409
        r_del_tamam = httpx.delete(f"{BASE_URL}/cards/{card_id}", headers=admin_h, timeout=10.0)
        assert r_del_tamam.status_code == 409
        assert "önce arşivlenmelidir" in r_del_tamam.json()["message"]

        # 8. Tamamlandi -> Arsivlendi -> Tamamlandi (restore) -> Arsivlendi -> DELETE (200)
        r_arch = httpx.post(f"{BASE_URL}/cards/{card_id}/archive", headers=admin_h, timeout=10.0)
        assert r_arch.status_code == 200
        assert r_arch.json()["durum"] == "Arsivlendi"

        r_rest = httpx.post(f"{BASE_URL}/cards/{card_id}/restore", headers=admin_h, timeout=10.0)
        assert r_rest.status_code == 200
        assert r_rest.json()["durum"] == "Tamamlandi"

        r_arch2 = httpx.post(f"{BASE_URL}/cards/{card_id}/archive", headers=admin_h, timeout=10.0)
        assert r_arch2.status_code == 200

        r_del_ok = httpx.delete(f"{BASE_URL}/cards/{card_id}", headers=admin_h, timeout=10.0)
        assert r_del_ok.status_code == 200

        # 9. Arsivli projeye yazma girisimleri -> 409
        r_parch = httpx.post(f"{BASE_URL}/projects/{proj_id}/archive", headers=admin_h, timeout=10.0)
        assert r_parch.status_code == 200

        r_write_arch_card = httpx.post(
            f"{BASE_URL}/projects/{proj_id}/cards",
            headers=admin_h,
            json={"baslik": "Arsivli projeye kart eklenemez"},
            timeout=10.0,
        )
        assert r_write_arch_card.status_code == 409

        r_write_arch_note = httpx.post(
            f"{BASE_URL}/projects/{proj_id}/notes",
            headers=admin_h,
            json={"anahtar": "Not", "bilgi": "Arsivli projeye eklenemez"},
            timeout=10.0,
        )
        assert r_write_arch_note.status_code == 409
    finally:
        cleanup_project_admin(proj_id)
