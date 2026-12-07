from __future__ import annotations

import subprocess
from typing import Any

import httpx

BASE_URL = "http://127.0.0.1:8000/api/v1"
WS_BASE_URL = "ws://127.0.0.1:8000/api/v1"
MAILPIT_URL = "http://127.0.0.1:8025/api/v1"

USERS = {
    "MA": {
        "id": "10000000-0000-0000-0000-000000000001",
        "ad_soyad": "Mehmet Akif Akdöl",
        "eposta": "makif@ahsatech.local",
        "parola": "AhsaAdmin2026!",
    },
    "Y1": {
        "id": "10000000-0000-0000-0000-000000000002",
        "ad_soyad": "Yazılımcı 1",
        "eposta": "yazilimci1@ahsatech.local",
        "parola": "AhsaDev12026!",
    },
    "Y2": {
        "id": "10000000-0000-0000-0000-000000000003",
        "ad_soyad": "Yazılımcı 2",
        "eposta": "yazilimci2@ahsatech.local",
        "parola": "AhsaDev22026!",
    },
    "Y3": {
        "id": "10000000-0000-0000-0000-000000000004",
        "ad_soyad": "Yazılımcı 3",
        "eposta": "yazilimci3@ahsatech.local",
        "parola": "AhsaDev32026!",
    },
}

PROJECTS = {
    "DESTEK": "20000000-0000-0000-0000-000000000001",
    "MUSTERI_A": "20000000-0000-0000-0000-000000000002",
    "MOBIL": "20000000-0000-0000-0000-000000000003",
}


def login(key_or_email: str, password: str | None = None) -> dict[str, Any]:
    if key_or_email in USERS and password is None:
        eposta = USERS[key_or_email]["eposta"]
        parola = USERS[key_or_email]["parola"]
    else:
        eposta = key_or_email
        parola = password or ""
    resp = httpx.post(
        f"{BASE_URL}/auth/login",
        json={"eposta": eposta, "parola": parola},
        timeout=15.0,
    )
    assert resp.status_code == 200, f"Login failed for {eposta}: {resp.status_code} {resp.text}"
    return resp.json()


def auth_headers(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


def psql_app(sql: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [
            "docker",
            "compose",
            "-f",
            "infra/docker-compose.yml",
            "exec",
            "-T",
            "db",
            "psql",
            "-t",
            "-A",
            "-U",
            "gorevakis_app",
            "-d",
            "gorevakis",
        ],
        input=sql,
        text=True,
        capture_output=True,
        check=False,
    )


def psql_admin(sql: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [
            "docker",
            "compose",
            "-f",
            "infra/docker-compose.yml",
            "exec",
            "-T",
            "db",
            "sh",
            "-c",
            'psql -v ON_ERROR_STOP=1 -t -A -U "$POSTGRES_USER" -d "$POSTGRES_DB"',
        ],
        input=sql,
        text=True,
        capture_output=True,
        check=False,
    )


def cleanup_project_admin(project_id: str) -> None:
    sql = f"""
    BEGIN;
    UPDATE proje SET arsivlendi_mi = FALSE WHERE id = '{project_id}';
    DELETE FROM bildirim WHERE kart_id IN (SELECT id FROM gorev_karti WHERE proje_id = '{project_id}');
    DELETE FROM yorum WHERE kart_id IN (SELECT id FROM gorev_karti WHERE proje_id = '{project_id}');
    DELETE FROM alt_gorev WHERE kart_id IN (SELECT id FROM gorev_karti WHERE proje_id = '{project_id}');
    UPDATE gorev_karti SET durum = 'Tamamlandi' WHERE proje_id = '{project_id}' AND durum = 'Devam Ediyor';
    UPDATE gorev_karti SET durum = 'Arsivlendi' WHERE proje_id = '{project_id}' AND durum = 'Tamamlandi';
    DELETE FROM gorev_karti WHERE proje_id = '{project_id}';
    DELETE FROM proje_notu WHERE proje_id = '{project_id}';
    DELETE FROM proje_uyesi WHERE proje_id = '{project_id}';
    DELETE FROM proje WHERE id = '{project_id}';
    COMMIT;
    """
    res = psql_admin(sql)
    assert res.returncode == 0, f"cleanup_project_admin failed: {res.stderr}"
