# AUDIT_REPORT_FAZ_1 — Canlı Altyapı, Şema, RLS, Seed ve Yedekleme Denetim Raporu

**Proje:** GörevAkış (AhsaTech Kurum İçi Proje ve Görev Yönetimi Sistemi — BZ 313 Ekip 9)  
**Faz:** FAZ 1 (Docker Compose Altyapı, 9 Varlıklı PostgreSQL 16 Şeması, Durum Makinesi, `FORCE RLS`, `pgcrypto`, `demo_seed.sql`, Yedekleme/Geri Yükleme)  
**Tarih:** 2026-12-07  
**Tek Doğruluk Kaynağı (SSOT):** `docs/referans/GorevAkis_Odev2_Gereksinim_ve_Risk_Raporu_v4.pdf`

---

## 1. FAZ 1 Özet ve Teslimat Kontrolü

| Bileşen | Durum | Açıklama |
|---|---|---|
| `infra/docker-compose.yml` (`db`, `mailpit`) | **BAŞARILI** | `gorevakis_db` (`postgres:16-alpine`, `5432/tcp` yalnızca iç ağda `expose`) ve `gorevakis_mailpit` (`127.0.0.1:8025->8025/tcp`) `healthy` |
| `db/migrations/001..005` | **BAŞARILI** | Sıfır hatayla uygulandı; 9 tablo, 36 RLS politikası, durum makinesi trigger'ları, `pgcrypto`, `pg_trgm` GIN indeksleri, `gorevakis_app` (`NOBYPASSRLS`) |
| `db/seed/demo_seed.sql` | **BAŞARILI** | Python `argon2-cffi` ile üretilmiş gerçek `argon2id` özetleri; 4 kullanıcı, 3 proje, 7 üyelik, 3 şifreli proje notu, 10 kart, 3 alt görev, 2 yorum, 1 davet, 2 bildirim |
| Güvenlik Kırmızı Çizgisi (`.env`) | **KORUNDU** | `infra/.env` dosyası hiç okunmadı, düzenlenmedi veya çıktıya basılmadı |
| `infra/scripts/backup.sh` & `restore.sh` | **BAŞARILI** | Gerçek yedekleme `0 sn`, geçici test veritabanında geri yükleme `1 sn` (`< 3600 sn` — İOG-12) |

---

## 2. Demo Giriş Bilgileri ve Proje Rol Matrisi (`db/seed/demo_seed.sql`)

Tüm demo parolaları Python `argon2-cffi` (`$argon2id$v=19$m=65536,t=3,p=4$...`) ile özetlenmiştir ve parola politikasına (`>= 8` karakter, `>= 1` rakam) uygundur.

| UUID | Ad Soyad | E-posta | Parola | Kurum Rolü | Destek ve Bakım | Müşteri A Web Paneli | Mobil Uygulama 2.0 |
|---|---|---|---|---|---|---|---|
| `10000000-0000-0000-0000-000000000001` | Ahmet Kaya | `yonetici@ahsatech.local` | `AhsaAdmin2026!` | `Yonetici` | Yönetici | Yönetici | Yönetici |
| `10000000-0000-0000-0000-000000000002` | Elif Demir | `yazilimci1@ahsatech.local` | `AhsaDev12026!` | `Standart` | Proje Üyesi | Proje Üyesi | Proje Üyesi |
| `10000000-0000-0000-0000-000000000003` | Mehmet Yılmaz | `yazilimci2@ahsatech.local` | `AhsaDev22026!` | `Standart` | Proje Üyesi | İzleyici | Proje Üyesi |
| `10000000-0000-0000-0000-000000000004` | Zeynep Arslan | `yazilimci3@ahsatech.local` | `AhsaDev32026!` | `Standart` | Proje Üyesi | Proje Üyesi | **İzleyici** |

### Öne Çıkan Demo Senaryo Kayıtları
- **2 yorum + 3 alt görevli kart (İOG-09):** `30000000-0000-0000-0000-000000000001` (*Günlük PostgreSQL yedekleme doğrulaması* — `Destek ve Bakım`)
- **2 gün gecikmiş kart:** `30000000-0000-0000-0000-000000000002` (*SSL sertifika yenileme ve Nginx kontrolü* — `Devam Ediyor`, `son_tarih = NOW() - INTERVAL '2 days'`)
- **Sahipsiz kart (İOG-08):** `30000000-0000-0000-0000-000000000003` (*Sunucu disk kullanım alarmı eşik güncellemesi* — `sorumlu_id IS NULL`)
- **Arşivli kart:** `30000000-0000-0000-0000-000000000004` (*Eski log rotasyon betiğinin kaldırılması* — `Arsivlendi`, `sutun IS NULL`, `arsivlendi_mi = TRUE`)
- **Panoya eklenmeyi bekleyen kart (`Olusturuldu`):** `30000000-0000-0000-0000-000000000010` (*Bildirim rozeti sayacı ön hazırlığı* — `Mobil Uygulama 2.0`)
- **Şifreli Proje Notları (`pgcrypto` BYTEA):** Her 3 projede 1'er adet (`22000000-...0001..0003`)

---

## 3. Canlı Doğrulama Kanıtları (Birebir Terminal Çıktıları)

### Kanıt 1: `docker compose ps` (`5432` Dışa Kapalı), `gorevakis_app` Rolü ve 9 Tabloda `FORCE RLS`

```text
=== KANIT 1A: docker compose ps ===
NAME                IMAGE                   COMMAND                  SERVICE   CREATED              STATUS                        PORTS
gorevakis_db        postgres:16-alpine      "docker-entrypoint.s…"   db        About a minute ago   Up About a minute (healthy)   5432/tcp
gorevakis_mailpit   axllent/mailpit:v1.21   "/mailpit"               mailpit   About a minute ago   Up About a minute (healthy)   127.0.0.1:8025->8025/tcp

=== KANIT 1B: 9 Tablo, RLS/FORCE RLS ve gorevakis_app rol ozellikleri ===
    rolname    | rolsuper | rolcreatedb | rolcreaterole | rolbypassrls 
---------------+----------+-------------+---------------+--------------
 gorevakis_app | f        | f           | f             | f
(1 row)

  tablo_adi  | relrowsecurity | relforcerowsecurity | politika_sayisi 
-------------+----------------+---------------------+-----------------
 alt_gorev   | t              | t                   |               4
 bildirim    | t              | t                   |               4
 davet       | t              | t                   |               4
 gorev_karti | t              | t                   |               4
 kullanici   | t              | t                   |               4
 proje       | t              | t                   |               4
 proje_notu  | t              | t                   |               4
 proje_uyesi | t              | t                   |               4
 yorum       | t              | t                   |               4
(9 rows)
```

---

### Kanıt 2: `yazilimci3@ahsatech.local` (`Mobil Uygulama 2.0` — İzleyici) ve Bağlamsız Oturum RLS Testleri

```text
=== KANIT 2: yazilimci3@ahsatech.local (Mobil Uygulama 2.0 - Izleyici) ve Baglamsiz Oturum ===
--- 2A: Baglamsiz oturum (app.current_user_id ayarlanmamis) -> 0 satir ---
 kullanici_sayisi | proje_sayisi | gorev_karti_sayisi | proje_notu_sayisi 
------------------+--------------+--------------------+-------------------
                0 |            0 |                  0 |                 0
(1 row)

--- 2B: yazilimci3@ahsatech.local oturumu ile Mobil Uygulama 2.0 kart okuma (OK) ---
           aktif_kullanici            
--------------------------------------
 10000000-0000-0000-0000-000000000004
(1 row)

                  id                  |                  baslik                   |    durum     |    sutun     
--------------------------------------+-------------------------------------------+--------------+--------------
 30000000-0000-0000-0000-000000000007 | Kanban kart dokunma hedefi iyileştirmesi  | Yapilacak    | Yapilacak
 30000000-0000-0000-0000-000000000008 | Çevrimdışı taslak saklama entegrasyonu    | Devam Ediyor | Devam Ediyor
 30000000-0000-0000-0000-000000000009 | JWT oturum ve 5 hatalı giriş kilidi testi | Tamamlandi   | Tamamlandi
 30000000-0000-0000-0000-000000000010 | Bildirim rozeti sayacı ön hazırlığı       | Olusturuldu  | 
(4 rows)

--- 2C: yazilimci3 -> Mobil Uygulama 2.0 proje_notu SELECT (RED: 0 satir) ---
 id | anahtar 
----+---------
(0 rows)

--- 2D: yazilimci3 -> Mobil Uygulama 2.0 gorev_karti INSERT (RED: RLS hatasi) ---
ERROR:  new row violates row-level security policy for table "gorev_karti"
--- 2E: yazilimci3 -> Mobil Uygulama 2.0 gorev_karti UPDATE (RED: UPDATE 0) ---
UPDATE 0
--- 2F: yazilimci3 -> Mobil Uygulama 2.0 gorev_karti DELETE (RED: DELETE 0) ---
DELETE 0
```

---

### Kanıt 3: Durum Makinesi Trigger Kanıtları (`Yapilacak -> Tamamlandi`, `Tamamlandi -> Silindi`, `Olusturuldu -> Yapilacak`)

```text
=== KANIT 3: Durum Makinesi Trigger Kanitlari (yazilimci1@ahsatech.local — Mobil Uygulama 2.0 Uyesi) ===
           aktif_kullanici            
--------------------------------------
 10000000-0000-0000-0000-000000000002
(1 row)

--- 3A: Yapilacak -> Tamamlandi (RED: Turkce trigger hata mesaji) ---
ERROR:  Kart önce Devam Ediyor sütununa taşınmalı
CONTEXT:  PL/pgSQL function fn_gorev_karti_before_update() line 29 at RAISE
--- 3B: Tamamlandi -> Silindi (RED: Turkce trigger hata mesaji) ---
ERROR:  Bu durumdaki kart doğrudan silinemez; önce arşivlenmelidir
CONTEXT:  PL/pgSQL function fn_gorev_karti_before_update() line 54 at RAISE
--- 3C: Olusturuldu -> Yapilacak (BASARILI gecis + sutun ve versiyon guncellemesi, ardindan ROLLBACK) ---
BEGIN
                  id                  |               baslik                |   durum   |   sutun   | versiyon 
--------------------------------------+-------------------------------------+-----------+-----------+----------
 30000000-0000-0000-0000-000000000010 | Bildirim rozeti sayacı ön hazırlığı | Yapilacak | Yapilacak |        2
(1 row)

UPDATE 1
ROLLBACK
```

---

### Kanıt 4: `proje_notu` Ham `BYTEA` Şifreli Görünüm ve Yetkili Üyeyle Çözümlenmiş Görünüm (`pgcrypto` — İOG-04)

```text
=== KANIT 4: proje_notu Ham BYTEA Sifreli Gorunum ve Yetkili Uyeyle Cozumlenmis Gorunum ===
             yetkili_uye              
--------------------------------------
 10000000-0000-0000-0000-000000000002
(1 row)

 enc_key_yuklendi 
------------------
 t
(1 row)

--- 4A: Ham sifreli BYTEA gorunumu (pg_typeof, boyut ve hex onizleme) ---
                  id                  |                anahtar                | veri_tipi | bayt_uzunlugu |                sifreli_hex_onizleme                 
--------------------------------------+---------------------------------------+-----------+---------------+-----------------------------------------------------
 22000000-0000-0000-0000-000000000003 | Mobil Uygulama İmzalama Anahtarı Notu | bytea     |           132 | c30d040703028228f39927c0fe0b74d27301cbdce83a2ca3...
(1 row)

--- 4B: Yetkili uye (yazilimci1@ahsatech.local) ile cozumlenmis gorunum ---
                  id                  |                anahtar                |                         cozumlenmis_bilgi                          
--------------------------------------+---------------------------------------+--------------------------------------------------------------------
 22000000-0000-0000-0000-000000000003 | Mobil Uygulama İmzalama Anahtarı Notu | keystore=/secure/ahsatech-mobile2.jks alias=gorevakis_release_2026
(1 row)
```

---

### Kanıt 5: `backup.sh` ve Geçici Test Veritabanında `restore.sh` Gerçek Süre Ölçümü (İOG-12 `< 60 dk`)

```text
=== KANIT 5A: backup.sh ===
[BACKUP] Basladi: db=gorevakis, hedef=/backups/gorevakis_20261207_203726.sql.gz
[BACKUP] Tamamlandi: dosya=/backups/gorevakis_20261207_203726.sql.gz, boyut=9432 bayt, sure=0 sn

=== KANIT 5B: restore.sh (gecici veritabani: gorevakis_restore_test) ===
[RESTORE] Basladi: kaynak=/backups/gorevakis_20261207_203726.sql.gz, hedef_db=gorevakis_restore_test
NOTICE:  database "gorevakis_restore_test" does not exist, skipping
DROP DATABASE
CREATE DATABASE
[RESTORE] Dogrulama (9 varlik ve satir sayilari):
  tablename  | row_count 
-------------+-----------
 alt_gorev   |         3
 bildirim    |         2
 davet       |         1
 gorev_karti |        10
 kullanici   |         4
 proje       |         3
 proje_notu  |         3
 proje_uyesi |         7
 yorum       |         2
(9 rows)

[RESTORE] Tamamlandi: hedef_db=gorevakis_restore_test, sure=1 sn (Hedef IOG-12: < 3600 sn)

=== KANIT 5C: Gecici test veritabani temizligi ===
DROP DATABASE
```

---

## 4. FAZ 1 Kapanış ve Durma Bildirimi

- **FAZ 1 Durumu:** **TAMAMLANDI.**
- **Sonraki Adım:** Denetçi / Kullanıcı onayı alınmadan **FAZ 2'ye (Backend Modüler Monolit & Realtime)** geçilmeyecektir.
