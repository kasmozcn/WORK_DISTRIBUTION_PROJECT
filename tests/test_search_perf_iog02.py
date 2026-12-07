from __future__ import annotations

import time
import httpx

from tests.conftest import BASE_URL, auth_headers, cleanup_project_admin, login, psql_admin


def test_search_performance_500_cards_20_queries_under_300ms_iog02() -> None:
    admin_h = auth_headers(login("MA")["access_token"])

    # 500 kartlik gecici performans projesi olustur
    r_proj = httpx.post(
        f"{BASE_URL}/projects",
        headers=admin_h,
        json={"baslik": "PERF-500 Arama Test Projesi", "amac_konu": "IOG-02 arama gecikme olcumu"},
        timeout=10.0,
    )
    assert r_proj.status_code == 201
    proj_id = r_proj.json()["id"]

    try:
        seed_sql = f"""
        BEGIN;
        SET LOCAL app.seed_mode = 'on';
        INSERT INTO gorev_karti (proje_id, sorumlu_id, baslik, not_metni, durum, sutun, sira, arsivlendi_mi)
        SELECT
            '{proj_id}'::uuid,
            '10000000-0000-0000-0000-000000000001'::uuid,
            'PERF500 #' || g || ' ' || CASE (g % 5)
                WHEN 0 THEN 'yedekleme sunucu bakimi'
                WHEN 1 THEN 'oturum guvenlik denetimi'
                WHEN 2 THEN 'veritabani indeks iyilestirme'
                WHEN 3 THEN 'mobil bildirim akisi'
                ELSE 'eposta smtp dagitim kontrolu'
            END,
            'Performans testi notu #' || g || ' AhsaTech kurum ici kayit',
            CASE (g % 4)
                WHEN 0 THEN 'Yapilacak'
                WHEN 1 THEN 'Devam Ediyor'
                WHEN 2 THEN 'Tamamlandi'
                ELSE 'Arsivlendi'
            END,
            CASE (g % 4)
                WHEN 0 THEN 'Yapilacak'
                WHEN 1 THEN 'Devam Ediyor'
                WHEN 2 THEN 'Tamamlandi'
                ELSE NULL
            END,
            g * 100.0,
            (g % 4 = 3)
        FROM generate_series(1, 500) AS g;
        COMMIT;
        """
        res = psql_admin(seed_sql)
        assert res.returncode == 0, res.stderr

        queries = [
            "yedekleme", "oturum", "indeks", "mobil", "smtp",
            "PERF500 #1", "PERF500 #250", "PERF500 #499", "AhsaTech", "guvenlik",
            "bakimi", "dagitim", "bildirim", "sunucu", "kontrolu",
            "eslesmeyen_kelime_xyz1", "eslesmeyen_kelime_xyz2", "eslesmeyen_kelime_xyz3",
            "eslesmeyen_kelime_xyz4", "eslesmeyen_kelime_xyz5",
        ]
        assert len(queries) == 20

        timings_ms: list[float] = []
        with httpx.Client(timeout=10.0) as client:
            # Baglanti isinmasi
            client.get(f"{BASE_URL}/search", params={"q": "PERF500", "scope": "all"}, headers=admin_h)

            for q in queries:
                t0 = time.perf_counter()
                r = client.get(f"{BASE_URL}/search", params={"q": q, "scope": "all"}, headers=admin_h)
                elapsed_ms = (time.perf_counter() - t0) * 1000.0
                assert r.status_code == 200
                timings_ms.append(elapsed_ms)

        min_ms = min(timings_ms)
        avg_ms = sum(timings_ms) / len(timings_ms)
        max_ms = max(timings_ms)
        print(f"\n[IOG-02] 500 kart / 20 sorgu: min={min_ms:.2f} ms, ort={avg_ms:.2f} ms, maks={max_ms:.2f} ms")
        assert max_ms < 300.0, f"IOG-02 hedefi (< 300 ms) asildi: maks={max_ms:.2f} ms"
    finally:
        cleanup_project_admin(proj_id)
