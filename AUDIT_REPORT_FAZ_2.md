# AUDIT_REPORT_FAZ_2 — FAZ 1 Hizalama, Backend Modüler Monolit, Realtime ve Otomatik Test Denetim Raporu

**Proje:** GörevAkış (AhsaTech Kurum İçi Proje ve Görev Yönetimi Sistemi — BZ 313 Ekip 9)  
**Faz:** FAZ 2 (FAZ 1 Hizalama Düzeltmeleri + FastAPI Modüler Monolit + WebSocket Realtime + Mailpit + 8 Otomatik Pytest Paketi)  
**Tarih:** 2026-12-07  
**Tek Doğruluk Kaynağı (SSOT):** `docs/referans/GorevAkis_Odev2_Gereksinim_ve_Risk_Raporu_v4.pdf`

---

## 1. FAZ 1 Şartlı Onay Hizalama Düzeltmeleri

1. **`db/seed/demo_seed.sql` Rapor/Figma/Balsamiq Birebir Hizalaması:**
   - Kullanıcılar (gerçek `argon2id` özetleri korunarak):
     - `Mehmet Akif Akdöl` (`makif@ahsatech.local`, `Yonetici`, Parola: `AhsaAdmin2026!`)
     - `Yazılımcı 1` (`yazilimci1@ahsatech.local`, `Standart`, Parola: `AhsaDev12026!`)
     - `Yazılımcı 2` (`yazilimci2@ahsatech.local`, `Standart`, Parola: `AhsaDev22026!`)
     - `Yazılımcı 3` (`yazilimci3@ahsatech.local`, `Standart`, Parola: `AhsaDev32026!`)
   - Proje üyelikleri (Figma Ekran 2/4 birebir):
     - `Destek ve Bakım`: `MA`, `Y1`, `Y2`, `Y3` (4 üye etkin)
     - `Müşteri A Web Paneli`: `MA`, `Y1`, `Y3` etkin (`Y2` İzleyici)
     - `Mobil Uygulama 2.0`: `MA`, `Y2` etkin (`Y1` ve `Y3` İzleyici)
   - `Destek ve Bakım` kartları:
     - `"Müşteri A için demo ortamı kur"` (`Yapilacak`, Sorumlu: `Yazılımcı 3`)
     - `"Mobil girişte oturum düşme hatasını incele"` (`Yapilacak`, Sorumlu: `Yazılımcı 3`, **3 alt görev + 2 yorum**)
     - `"Sunucu yedeklerini kontrol et"` (`Yapilacak`, Sorumlu: `Mehmet Akif Akdöl`, **2 gün gecikmiş**)
     - `"Kasım bakım takvimini hazırla"` (`Yapilacak`, **Sahipsiz** — `sorumlu_id IS NULL`)
     - `"İç ağ SSL sertifikasını yenile"` (`Devam Ediyor`), `"PostgreSQL 16 güvenlik yamalarını uygula"` (`Tamamlandi`), `"Eylül yedek raporu"` (`Arsivlendi`), ayrıca `Mobil Uygulama 2.0`'da `"Bildirim rozeti sayacı ön hazırlığı"` (`Olusturuldu`) ve 3 şifreli `Proje Notu`.
2. **Fiziksel `DELETE` Trigger Doğrulaması (`003_state_machine_and_rank.sql`):**
   - `Devam Ediyor` ve `Tamamlandi` kartlarına doğrudan `DELETE FROM gorev_karti` çalıştırıldığında `fn_gorev_karti_before_delete()` trigger'ı her ikisini de `ERROR: Bu durumdaki kart doğrudan silinemez; önce arşivlenmelidir` mesajıyla engelledi.
3. **Ön-Kimlik Doğrulama `SECURITY DEFINER` Yardımcıları (`db/migrations/006_auth_security_definer.sql`):**
   - `gorevakis_app` (`NOBYPASSRLS`) kısıtını ve 9 tablodaki 36 `FORCE RLS` politikasını hiç gevşetmeden, oturum öncesi giriş/kilit/davet kabul/şifre sıfırlama/24s teslim hatırlatma akışları için dar kapsamlı `SECURITY DEFINER` (`SET search_path = public, pg_temp`) fonksiyonları eklendi.

---

## 2. Backend Modüler Monolit ve Docker Durumu

### 2.1. `docker compose --profile app ps` Çıktısı

```text
NAME                IMAGE                   COMMAND                  SERVICE   CREATED          STATUS                    PORTS
gorevakis_backend   infra-backend           "uvicorn app.main:ap…"   backend   59 seconds ago   Up 57 seconds             127.0.0.1:8000->8000/tcp
gorevakis_db        postgres:16-alpine      "docker-entrypoint.s…"   db        18 minutes ago   Up 18 minutes (healthy)   5432/tcp
gorevakis_mailpit   axllent/mailpit:v1.21   "/mailpit"               mailpit   18 minutes ago   Up 18 minutes (healthy)   127.0.0.1:8025->8025/tcp
```

### 2.2. Uygulanan Modüller (`backend/app/`)
- **Çekirdek:** `config.py`, `db.py` (`gorevakis_app`, işlem içi `SET LOCAL app.current_user_id` / `app.current_user_role` / `app.enc_key`, %100 parametreli sorgular), `security.py` (`argon2id`, parola politikası `>=8` & `>=1` rakam, JWT), `errors.py` (SQL/stack trace sızdırmayan *"Ne oldu + neden oldu + şimdi ne yapmalı"* Türkçe JSON hata yanıtları), `deps.py` (30 dk idle timeout, pasif hesap ve oturum sürümü doğrulaması).
- **Modüller:** `modules/auth`, `modules/profile`, `modules/team`, `modules/mailer` (Mailpit SMTP + 24s teslim hatırlatma arka plan döngüsü), `modules/projects`, `modules/notes` (`pgcrypto`), `modules/cards` (idempotent ekleme, durum makinesi, optimistic locking, kesirli sıra & `< 1e-6` reindex, atomik `"Ben alırım"`, alt görev, yorum), `modules/notifications`, `modules/search` (`pg_trgm`), `modules/realtime` (`POST /api/v1/ws/ticket` 30 sn tek kullanımlık bilet + ilk mesaj `{"type":"auth","token":...}`).

---

## 3. Otomatik Test Paketi Sonuçları (`pytest -v -s tests/`) — %100 Geçti

### 3.1. Tam Paket Birebir Terminal Çıktısı (`12 passed / 0 failed`)

```text
============================= test session starts =============================
platform win32 -- Python 3.12.4, pytest-9.2.0, pluggy-1.7.0 -- C:\Users\Alper TOKER\AppData\Local\Programs\Python\Python312\python.exe
cachedir: .pytest_cache
rootdir: C:\gorev_akis
plugins: anyio-4.4.0, dash-3.1.1
collecting ... collected 12 items

tests/test_auth_lockout_kvkk.py::test_argon2id_hashes_no_plaintext_or_sha1 PASSED
tests/test_auth_lockout_kvkk.py::test_kvkk_aydinlatma_fields PASSED
tests/test_auth_lockout_kvkk.py::test_invite_mailpit_lockout_reset_idle_timeout_and_reactivate PASSED
tests/test_concurrency_claim.py::test_concurrent_claim_ten_trials_iog08 PASSED
tests/test_delete_cascade_iog09.py::test_delete_card_cascades_two_comments_and_three_subtasks_iog09 PASSED
tests/test_idempotency_create.py::test_idempotent_card_create_iog07 PASSED
tests/test_realtime_latency_iog01.py::test_realtime_ws_move_latency_20_trials_under_500ms_iog01 
[IOG-01] 20/20 WS tasima gecikmesi: min=12.19 ms, ort=15.75 ms, maks=24.90 ms
PASSED
tests/test_rls_negative.py::test_unauthenticated_requests_return_401 PASSED
tests/test_rls_negative.py::test_viewer_can_read_cards_but_blocked_on_all_writes_and_notes PASSED
tests/test_rls_negative.py::test_passive_user_blocked_in_api_and_direct_db_rls_zero_rows PASSED
tests/test_search_perf_iog02.py::test_search_performance_500_cards_20_queries_under_300ms_iog02 
[IOG-02] 500 kart / 20 sorgu: min=19.54 ms, ort=26.03 ms, maks=37.63 ms
PASSED
tests/test_state_machine.py::test_state_machine_allowed_forbidden_optimistic_lock_and_archived_project PASSED

======================= 12 passed, 3 warnings in 29.16s =======================
```

### 3.2. Kritik Ölçülebilir Gereksinim (İOG) Kanıt Özeti

| Gereksinim | Hedef | Gerçekleşen Ölçüm | Sonuç |
|---|---|---|---|
| **İOG-01** (Anlık Pano Yansıma) | 20/20 taşıma `<= 500 ms` | `min=12.19 ms`, `ort=15.75 ms`, `maks=24.90 ms` (20/20) | **GEÇTİ** |
| **İOG-02** (500 Kartta Arama) | 20/20 sorgu `< 300 ms` | `min=19.54 ms`, `ort=26.03 ms`, `maks=37.63 ms` (20/20) | **GEÇTİ** |
| **İOG-04 / R4** (RLS & Proje Notu) | İzleyici 4/4 yazma + notlar `403`; pasif kullanıcı API engel + DB RLS `0 satır` | 4/4 yazma `403`, notlar GET/POST `403`, pasif DB RLS `0` | **GEÇTİ** |
| **İOG-07** (Idempotent Kart Ekleme) | Aynı `client_request_id` -> tam 1 kayıt | 3 tekrarlı istek (`201`, `200`, `200`) -> DB `count = 1` | **GEÇTİ** |
| **İOG-08** (Eşzamanlı `"Ben alırım"`) | 10/10 yarışta tam 1 `200`, 1 `409` (`"Bu iş az önce alındı"`) | 10/10 denemede tam 1 kazanan, her iki oturumda aynı sorumlu | **GEÇTİ** |
| **İOG-09** (Cascade Silme) | 2 yorum + 3 alt görevli kart silinince `0` kalan kayıt | DB toplam kalan (`kart + alt_gorev + yorum`) = `0` | **GEÇTİ** |
| **İOG-11 / İOG-12** (Auth & KVKK) | `argon2id`, 5 deneme / 15 dk kilit, 30 dk idle, Mailpit davet/sıfırlama, KVKK | Tümü canlı doğrulandı (`argon2id` dışı `0` kayıt) | **GEÇTİ** |

---

## 4. Mailpit Canlı E-posta Teslim Kanıtı (`http://127.0.0.1:8025/api/v1/messages`)

```text
Toplam Mailpit mesaji: 4
- 2026-12-07T20:52:53.794+03:00 | To: ['test_uye_cee4f4db@ahsatech.local'] | Subject: GörevAkış — Şifre Sıfırlama Bağlantısı
- 2026-12-07T20:52:50.089+03:00 | To: ['test_uye_cee4f4db@ahsatech.local'] | Subject: GörevAkış — AhsaTech Ekip Daveti
- 2026-12-07T20:51:43.25+03:00 | To: ['test_uye_e107175b@ahsatech.local'] | Subject: GörevAkış — AhsaTech Ekip Daveti
- 2026-12-07T20:48:44.565+03:00 | To: ['yazilimci1@ahsatech.local'] | Subject: GörevAkış — Teslim Hatırlatması: İç ağ SSL sertifikasını yenile
```

*(Davet, Şifre Sıfırlama ve 24 saatlik Teslim Hatırlatması e-postalarının tamamı dış push servisi kullanmadan kurum içi Mailpit SMTP üzerinden teslim edilmiştir.)*

---

## 5. Test Sonrası Temiz Veritabanı ve Demo Doğrulaması

```text
  tablename  | row_count 
-------------+-----------
 alt_gorev   |         3
 bildirim    |         3
 davet       |         1
 gorev_karti |        12
 kullanici   |         4
 proje       |         3
 proje_notu  |         3
 proje_uyesi |         9
 yorum       |         2
(9 rows)

     ad_soyad      |          eposta           |   rol    | aktif_mi 
-------------------+---------------------------+----------+----------
 Mehmet Akif Akdöl | makif@ahsatech.local      | Yonetici | t
 Yazılımcı 1       | yazilimci1@ahsatech.local | Standart | t
 Yazılımcı 2       | yazilimci2@ahsatech.local | Standart | t
 Yazılımcı 3       | yazilimci3@ahsatech.local | Standart | t
(4 rows)

                   baslik                   |    durum     |      sorumlu      | alt_gorev | yorum | gecikmis 
--------------------------------------------+--------------+-------------------+-----------+-------+----------
 Eylül yedek raporu                         | Arsivlendi   | Mehmet Akif Akdöl |         0 |     0 | f
 İç ağ SSL sertifikasını yenile             | Devam Ediyor | Yazılımcı 1       |         0 |     0 | f
 PostgreSQL 16 güvenlik yamalarını uygula   | Tamamlandi   | Yazılımcı 2       |         0 |     0 | f
 Müşteri A için demo ortamı kur             | Yapilacak    | Yazılımcı 3       |         0 |     0 | f
 Mobil girişte oturum düşme hatasını incele | Yapilacak    | Yazılımcı 3       |         3 |     2 | f
 Sunucu yedeklerini kontrol et              | Yapilacak    | Mehmet Akif Akdöl |         0 |     0 | t
 Kasım bakım takvimini hazırla              | Yapilacak    | (Sahipsiz)        |         0 |     0 | f
(7 rows)
```

---

## 6. FAZ 2 Kapanış ve Durma Bildirimi

- **FAZ 2 Durumu:** **TAMAMLANDI (12/12 otomatik test %100 geçti, veritabanı temiz).**
- **Sonraki Adım:** Denetçi / Kullanıcı onayı alınmadan **FAZ 3'e (Flutter Web + Mobile — 12 Ekran)** geçilmeyecektir.
