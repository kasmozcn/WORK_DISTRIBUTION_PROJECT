from __future__ import annotations

import re
import uuid
import httpx

from tests.conftest import BASE_URL, MAILPIT_URL, auth_headers, login, psql_admin


def _find_mailpit_message(recipient: str, subject_substr: str) -> dict:
    r = httpx.get(f"{MAILPIT_URL}/messages", timeout=10.0)
    assert r.status_code == 200
    for msg in r.json().get("messages", []):
        to_addrs = [t.get("Address", "").lower() for t in msg.get("To", [])]
        if recipient.lower() in to_addrs and subject_substr in msg.get("Subject", ""):
            detail = httpx.get(f"{MAILPIT_URL}/message/{msg['ID']}", timeout=10.0)
            assert detail.status_code == 200
            return detail.json()
    raise AssertionError(f"Mailpit'te beklenen e-posta bulunamadi: to={recipient}, subject~={subject_substr}")


def test_argon2id_hashes_no_plaintext_or_sha1() -> None:
    res = psql_admin("SELECT count(*) FROM kullanici WHERE parola_ozeti NOT LIKE '$argon2id$%';")
    assert res.returncode == 0
    assert res.stdout.strip() == "0", f"Argon2id disi parola ozeti bulundu: {res.stdout}"


def test_kvkk_aydinlatma_fields() -> None:
    r = httpx.get(f"{BASE_URL}/kvkk/aydinlatma", timeout=10.0)
    assert r.status_code == 200
    data = r.json()
    assert "AhsaTech" in data["veri_sorumlusu"]
    assert data["isleme_amaci"]
    assert data["saklama_suresi"]
    assert len(data["haklar_madde_11"]) >= 5


def test_invite_mailpit_lockout_reset_idle_timeout_and_reactivate() -> None:
    admin_h = auth_headers(login("MA")["access_token"])
    suffix = uuid.uuid4().hex[:8]
    email = f"test_uye_{suffix}@ahsatech.local"
    created_user_id: str | None = None
    invite_id: str | None = None

    try:
        # 1. Yonetici davet gonderir -> Mailpit'e dusmeli
        r_inv = httpx.post(
            f"{BASE_URL}/team/invites",
            headers=admin_h,
            json={"eposta": email},
            timeout=10.0,
        )
        assert r_inv.status_code == 201, r_inv.text
        inv_data = r_inv.json()
        invite_id = inv_data["id"]
        assert inv_data["durum"] == "Bekliyor"

        inv_mail = _find_mailpit_message(email, "Davet")
        m = re.search(r"Davet Kodu:\s*([A-Za-z0-9_\-]+)", inv_mail.get("Text", ""))
        assert m, f"Davet kodu e-postada bulunamadi: {inv_mail.get('Text', '')}"
        invite_token = m.group(1)

        # 2. Zayif sifre reddi (>=8 karakter & >=1 rakam)
        r_weak = httpx.post(
            f"{BASE_URL}/auth/invite/accept",
            json={"token": invite_token, "ad_soyad": "Test Üye", "parola": "zayifsifre"},
            timeout=10.0,
        )
        assert r_weak.status_code == 400

        # 3. Gecerli sifreyle davet kabul -> hesap acilir
        r_acc = httpx.post(
            f"{BASE_URL}/auth/invite/accept",
            json={"token": invite_token, "ad_soyad": "Test Üye", "parola": "TestPass2026!"},
            timeout=10.0,
        )
        assert r_acc.status_code == 200, r_acc.text
        created_user_id = r_acc.json()["user"]["id"]
        user_token = r_acc.json()["access_token"]

        # 4. 30 dk idle timeout testi -> 401
        psql_admin(
            f"UPDATE kullanici SET son_aktivite_tarihi = NOW() - INTERVAL '31 minutes' WHERE id = '{created_user_id}';"
        )
        r_idle = httpx.get(f"{BASE_URL}/auth/me", headers=auth_headers(user_token), timeout=10.0)
        assert r_idle.status_code == 401
        assert r_idle.json()["code"] == "SESSION_IDLE_TIMEOUT"

        # 5. 5 ardısık hatali giris -> 15 dk kilit (403)
        for attempt in range(1, 5):
            r_bad = httpx.post(
                f"{BASE_URL}/auth/login",
                json={"eposta": email, "parola": f"YanlisSifre{attempt}!"},
                timeout=10.0,
            )
            assert r_bad.status_code == 401, f"Deneme {attempt}: {r_bad.status_code}"

        r_lock = httpx.post(
            f"{BASE_URL}/auth/login",
            json={"eposta": email, "parola": "YanlisSifre5!"},
            timeout=10.0,
        )
        assert r_lock.status_code == 403
        assert r_lock.json()["code"] == "ACCOUNT_LOCKED"

        # Kilitliyken dogru sifre bile 403 donmeli
        r_still_locked = httpx.post(
            f"{BASE_URL}/auth/login",
            json={"eposta": email, "parola": "TestPass2026!"},
            timeout=10.0,
        )
        assert r_still_locked.status_code == 403

        # 6. Sifremi unuttum -> Mailpit uzerinden sifirlama e-postasi ve kilit sifirlama
        r_req = httpx.post(
            f"{BASE_URL}/auth/password-reset/request",
            json={"eposta": email},
            timeout=10.0,
        )
        assert r_req.status_code == 200

        reset_mail = _find_mailpit_message(email, "Şifre Sıfırlama")
        rm = re.search(r"Sıfırlama Kodu:\s*([A-Za-z0-9_\-]+)", reset_mail.get("Text", ""))
        assert rm, f"Sifirlama kodu bulunamadi: {reset_mail.get('Text', '')}"
        reset_token = rm.group(1)

        r_conf = httpx.post(
            f"{BASE_URL}/auth/password-reset/confirm",
            json={"token": reset_token, "yeni_parola": "YeniPass2026!"},
            timeout=10.0,
        )
        assert r_conf.status_code == 200

        # Yeni sifreyle giris basarili
        new_login = login(email, "YeniPass2026!")
        assert new_login["user"]["eposta"] == email

        # 7. Pasiflestirme -> ayni e-posta ile davet denemesinde "Hesabi yeniden ac" onerisi -> yeniden acma
        r_deact = httpx.post(f"{BASE_URL}/team/users/{created_user_id}/deactivate", headers=admin_h, timeout=10.0)
        assert r_deact.status_code == 200

        r_reinv = httpx.post(f"{BASE_URL}/team/invites", headers=admin_h, json={"eposta": email}, timeout=10.0)
        assert r_reinv.status_code == 409
        assert "Hesabı yeniden aç" in r_reinv.json()["message"]

        r_react = httpx.post(f"{BASE_URL}/team/users/{created_user_id}/reactivate", headers=admin_h, timeout=10.0)
        assert r_react.status_code == 200
        assert r_react.json()["aktif_mi"] is True
    finally:
        if invite_id:
            psql_admin(f"DELETE FROM davet WHERE id = '{invite_id}';")
        if created_user_id:
            psql_admin(f"DELETE FROM kullanici WHERE id = '{created_user_id}';")
