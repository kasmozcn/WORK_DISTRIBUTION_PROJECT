# AUDIT_REPORT_FAZ_0 — Ortam Tespiti, Mimari Plan ve API Sözleşmesi

**Proje:** GörevAkış (AhsaTech Kurum İçi Proje ve Görev Yönetimi Sistemi — BZ 313 Ekip 9)  
**Faz:** FAZ 0 (Ortam Tespiti, Kesin Klasör Yapısı ve API Uç Nokta Sözleşmesi)  
**Tarih:** 2026-12-07  
**Tek Doğruluk Kaynağı (SSOT):** `docs/referans/GorevAkis_Odev2_Gereksinim_ve_Risk_Raporu_v4.pdf` (32 sayfa, v1.1, İmzalı Müşteri Onay Formu dahil)

> **Belge Notu:** `AGENTS.md` ve görev talimatında `.docx` uzantısı anılmakla birlikte `docs/referans/` dizininde yer alan fiili SSOT dosyası `GorevAkis_Odev2_Gereksinim_ve_Risk_Raporu_v4.pdf` (1.894.121 bayt) ve ekran prototipi `GorevAkis-prototip.pdf` (3.241.327 bayt) dosyalarıdır. Tüm 32 sayfa ve `TASARIM.V1/docs/tasarim/` diyagramları eksiksiz incelenmiştir.

---

## 1. Çalışma Ortamı Tespiti

**İşletim Sistemi:** Windows 10 (`Microsoft Windows NT 10.0.19045.0`)

| Araç / Bileşen | Durum | Tespit Edilen Sürüm / Konum | Faz Etkisi |
|---|---|---|---|
| `python` | **KURULU** | Python `3.12.4` (`...\Python312\python.exe`) — yüklü paketler: `fastapi 0.163.1`, `uvicorn 0.54.0`, `argon2-cffi 23.1.0`, `pytest 9.2.0` | FAZ 2 Backend & Testler için hazır |
| `node` / `npm` | **KURULU** | Node `v22.17.0`, NPM `10.9.2` (`D:\nodejs\`) | Yardımcı betikler / Web testleri için hazır |
| `git` | **KURULU** | `2.50.1.windows.1` (`C:\Program Files\Git\cmd\git.exe`) | Sürüm kontrolü hazır |
| `winget` | **KURULU** | `...\WindowsApps\winget.exe` | Eksik araçların kurulumu için kullanılabilir |
| `wsl` | **KISMİ** | `wsl.exe` mevcut, kurulu Linux dağıtımı yok | Docker Desktop WSL2 arka ucu için gerekebilir |
| `docker` / `docker-compose` | **EKSİK** | PATH ve `Program Files` içinde bulunamadı | **BLOKER (FAZ 1):** PostgreSQL 16 + Mailpit + Backup/Restore canlı doğrulaması için gerekli |
| `psql` | **EKSİK** | PATH ve `Program Files` içinde bulunamadı | Docker içinde `docker compose exec db psql` ile aşılabilir veya yerel kurulabilir |
| `flutter` / `dart` | **EKSİK** | PATH ve disk köklerinde bulunamadı (yalnızca eski `AppData\Local\Pub` önbelleği var) | **BLOKER (FAZ 3):** Flutter Web + Mobile derleme, widget testi ve responsive doğrulama için gerekli |

### FAZ 1 Öncesi Ortam Kararı (Denetçi / Kullanıcı Onayı Gerektirir)
1. **Docker Desktop (veya yerel PostgreSQL 16 + Mailpit):** FAZ 1 sonunda PostgreSQL 16 (RLS, `pgcrypto`, trigger, `pg_trgm`, seed, `backup.sh`/`restore.sh`) ve Mailpit'i canlı çalıştırıp doğrulamak için makinede Docker Desktop'ın kurulup başlatılması gerekmektedir.
2. **Flutter SDK:** FAZ 3'te 12 ekranın Flutter ile derlenip 3 çözünürlükte (`360×800`, `768×1024`, `1366×768`) test edilebilmesi için Flutter SDK kurulumu gerekecektir.
3. **Backend Teknoloji Seçimi:** Makinede `Python 3.12.4`, `FastAPI 0.163.1`, `uvicorn`, `argon2-cffi` ve `pytest` halihazırda kurulu olduğundan Backend Modüler Monolit katmanı **Python 3.12 + FastAPI + psycopg3 (parametreli sorgular + oturum içi RLS `SET LOCAL`) + native WebSocket (`<= 500 ms` Realtime) + aiosmtplib (Mailpit)** yığını ile geliştirilecektir.

---

## 2. Kesin Klasör ve Mimari Plan

```text
gorev_akis/
├── AGENTS.md
├── AUDIT_REPORT_FAZ_0.md
├── DEMO_KABUL_RAPORU.md                  # FAZ 4 çıktısı
├── docs/
│   └── referans/
│       ├── GorevAkis_Odev2_Gereksinim_ve_Risk_Raporu_v4.pdf
│       └── GorevAkis-prototip.pdf
├── TASARIM.V1/docs/tasarim/              # Onaylı diyagramlar ve prototip görselleri
├── infra/
│   ├── docker-compose.yml                # postgres:16 (5432 yalnızca expose), mailpit, backend, web
│   ├── .env.example                      # Tüm ortam değişkenleri şablonu (.env asla commit edilmez)
│   └── scripts/
│       ├── backup.sh                     # Günlük pg_dump kurum içi yedekleme (İOG-12)
│       └── restore.sh                    # Yedekten < 60 dk geri yükleme ve doğrulama (İOG-12)
├── db/
│   ├── migrations/
│   │   ├── 001_extensions_and_types.sql  # pgcrypto, pg_trgm, ENUM / CHECK tanımları
│   │   ├── 002_core_tables.sql           # Tam 9 varlık + FK + kısmi tekil indeksler + client_request_id
│   │   ├── 003_state_machine_and_rank.sql# Durum makinesi trigger'ı, kesirli sıra ve reindex fonksiyonu
│   │   ├── 004_search_indexes.sql        # pg_trgm GIN indeksleri (İOG-02 < 300 ms)
│   │   └── 005_rls_policies.sql          # 9 tablonun tamamında FORCE ROW LEVEL SECURITY + proje_notu şifreleme
│   └── seed/
│       ├── demo_seed.sql                 # AhsaTech 4 kullanıcı, 3 proje, örnek kartlar, alt görevler, yorumlar, proje notları
│       └── perf_500_seed.sql             # 500 kartlık İOG-02 performans testi verisi
├── backend/
│   ├── Dockerfile
│   ├── requirements.txt
│   └── app/
│       ├── main.py                       # FastAPI uygulaması, CORS, hata yakalayıcılar, zamanlayıcı (24s teslim hatırlatma)
│       ├── config.py                     # .env tabanlı ayarlar (kodda gizli anahtar YOK — İOG-11)
│       ├── db.py                         # psycopg3 bağlantı havuzu + RLS context (`app.current_user_id`, `app.current_user_role`, `app.enc_key`)
│       ├── security.py                   # argon2id özetleme, parola politikası (>=8 & >=1 rakam), JWT + 30 dk idle timeout, 5 hatalı giriş / 15 dk kilit
│       ├── modules/
│       │   ├── auth/                     # Giriş, çıkış, davet kabul, şifre sıfırlama, KVKK aydınlatma
│       │   ├── team/                     # Yönetici davet, Tekrar Gönder, pasifleştirme, hesabı yeniden açma, e-posta/rol düzenleme
│       │   ├── profile/                  # Kişisel bilgi, şifre değiştirme, bildirim tercihleri (e-posta kilitli)
│       │   ├── projects/                 # Proje oluşturma, künye, sütun görünüm sırası, arşivleme, üye atama/çıkarma
│       │   ├── notes/                    # Proje Notları (Key/Bilgi) — pgcrypto şifreli CRUD (İzleyiciye kapalı)
│       │   ├── cards/                    # Kart CRUD, idempotent ekleme, durum/sütun taşıma, atomik "Ben alırım", arşivle/geri al/sil, alt görev, yorum
│       │   ├── notifications/            # Uygulama içi hedefli bildirimler + okunmamış sayacı
│       │   ├── search/                   # Tümü / İşler / Projeler / Arşiv hızlı arama (< 300 ms)
│       │   ├── mailer/                   # Kurum içi SMTP (Mailpit) — davet, Tekrar Gönder, şifre sıfırlama, 24s teslim hatırlatma
│       │   └── realtime/                 # Proje bazlı WebSocket Hub (<= 500 ms anlık pano senkronizasyonu)
├── app/                                  # Flutter (Web + Mobile Responsive) — Dondurulmuş 12 Ekran
│   ├── pubspec.yaml
│   └── lib/
│       ├── main.dart
│       ├── core/                         # Tema (WCAG 2.2 AA >= 4.5:1), API istemcisi, WebSocket, çevrimdışı taslak koruması (İOG-07)
│       ├── models/                       # 9 varlık DTO'ları
│       ├── widgets/                      # Ortak bileşenler (>= 44x44 px dokunma hedefleri, avatar, alt menü, kart, gecikme/rol etiketleri)
│       └── screens/                      # 12 onaylı ekran + ilgili hata/onay/boş durum görünümleri
└── tests/
    ├── conftest.py
    ├── test_rls_negative.py              # İOG-04 & R4: İzleyici yazma/Proje Notu engeli, pasif/kayıtsız kullanıcı = 0 kayıt
    ├── test_state_machine.py             # US-06, US-14, Tablo 6.1: tüm izinli ve yasaklı geçişler + Türkçe mesajlar
    ├── test_concurrency_claim.py         # İOG-08: 10 eşzamanlı "Ben alırım" denemesi -> yalnız 1 kazanan, diğeri 409
    ├── test_idempotency_create.py        # İOG-07: aynı client_request_id ile tekrar gönderim -> tam 1 kayıt
    ├── test_auth_lockout_kvkk.py         # İOG-11, İOG-12, US-01, US-02: argon2id, 5 deneme / 15 dk kilit, 30 dk oturum, davet/pasif hesap
    ├── test_delete_cascade_iog09.py      # İOG-09: 2 yorum + 3 alt görevli kartta silme onayı ve 0 kalan kayıt
    ├── test_search_perf_iog02.py         # İOG-02: 500 kartta 20 sorgu < 300 ms
    └── test_realtime_latency_iog01.py    # İOG-01: 20 taşıma denemesi <= 500 ms
```

---

## 3. Veri Modeli Özeti (Tam 9 Varlık — SSOT Bölüm 5.2 & Tablo 5.1)

Sistemde **kesinlikle 9 tablo** oluşturulacaktır (ek tablo yok):

1. `kullanici` (`id`, `ad_soyad`, `eposta` UNIQUE, `telefon`, `rol` [`Yonetici`|`Standart`], `aktif_mi`, `atama_bildirimi_acik`, `teslim_bildirimi_acik`, `olusturma_tarihi` + güvenlik alanları: `parola_ozeti`, `hatali_giris_sayisi`, `kilit_bitis_tarihi`, `son_aktivite_tarihi`, `oturum_versiyonu`, `sifre_sifirlama_token_ozeti`, `sifre_sifirlama_son_gecerlilik`)
2. `davet` (`id`, `davet_eden_id`, `eposta`, `son_gecerlilik`, `durum` [`Bekliyor`|`Kabul Edildi`|`Suresi Doldu`|`Gonderilemedi`], `olusturma_tarihi`, `token_ozeti`) — kısmi tekil indeks: `UNIQUE(eposta) WHERE durum IN ('Bekliyor', 'Gonderilemedi')`
3. `bildirim` (`id`, `kullanici_id`, `kart_id` ON DELETE CASCADE, `tur` [`atama`|`teslim`], `mesaj`, `okundu_mu`, `olusturma_tarihi`)
4. `proje` (`id`, `baslik`, `amac_konu`, `sutun_sirasi`, `olusturma_tarihi`, `arsivlendi_mi`)
5. `proje_uyesi` (`id`, `proje_id`, `kullanici_id`, `gorev_alani`, `atanma_tarihi`, `ayrilma_tarihi`) — kısmi tekil indeks: `UNIQUE(proje_id, kullanici_id) WHERE ayrilma_tarihi IS NULL`
6. `proje_notu` (`id`, `proje_id`, `anahtar`, `bilgi` BYTEA `pgcrypto` şifreli, `olusturma_tarihi`) — RLS: yalnızca `Yonetici` ve etkin `Proje Üyesi` (`İzleyici` okuyamaz/yazamaz)
7. `gorev_karti` (`id`, `proje_id`, `sorumlu_id` NULL olabilir — yalnız aktif + etkin `Proje Üyesi` veya `Yonetici`, `baslik` <= 100, `not_metni`, `durum`, `sutun` NULL olabilir, `sira` DOUBLE PRECISION, `versiyon` INTEGER NOT NULL DEFAULT 1 [her güncellemede trigger ile +1 — Optimistic Locking, Tablo 3.2-4e], `son_tarih`, `olusturma_tarihi`, `arsivlendi_mi`, `client_request_id` UUID UNIQUE)
8. `alt_gorev` (`id`, `kart_id` ON DELETE CASCADE, `baslik`, `tamamlandi_mi`)
9. `yorum` (`id`, `kart_id` ON DELETE CASCADE, `yazan_id`, `icerik` <= 500, `tarih`)

### Güvenlik ve Yetkilendirme Katman Sırası
Her API isteğinde sırayla:
1. **Kimlik Doğrulama (`401 Unauthorized`):** Geçerli JWT + `aktif_mi = true` + 30 dakika boşta kalma (`son_aktivite_tarihi`) kontrolü.
2. **Yetkilendirme (`403 Forbidden`):** Sunucu rol denetimi + PostgreSQL işlem içi `SET LOCAL app.current_user_id` / `app.current_user_role` ile `FORCE ROW LEVEL SECURITY` politikaları. İzleyici veya yetkisiz rolün her türlü yazma girişimi istisnasız `403 Forbidden` döner.
3. **İş Kuralı / Çakışma (`400 Bad Request` / `404 Not Found` / `409 Conflict`):** Durum makinesi trigger'ı, arşivli proje/kart yazma girişimi (her yerde `409 Conflict`), eşzamanlı üstlenme/taşıma (`expected_version`) çakışmaları (`409 Conflict`), geçersiz `sorumlu_id` veya doğrulama hataları (`400 Bad Request`). Hata yanıtları asla SQL/stack trace sızdırmaz; *"Ne oldu + neden oldu + şimdi ne yapmalı"* ilkesine uyar.

---

## 4. Kesin API Uç Nokta Tablosu

Tüm REST uç noktaları `/api/v1` ön eki altındadır. Sunucu beklenmeyen hatalarda `500 Internal Server Error` (güvenli genel mesajla) döner.

### 4.1. Sistem & KVKK
| Yöntem | Yol | Yetki | Başarı Kodu | Hata Kodları | Açıklama / Gereksinim |
|---|---|---|---|---|---|
| `GET` | `/api/v1/health` | Açık | `200` | `500` | API ve PostgreSQL sağlık kontrolü |
| `GET` | `/api/v1/kvkk/aydinlatma` | Açık | `200` | — | KVKK m.10/m.11 aydınlatma metni (AhsaTech, amaç, saklama, haklar — İOG-12) |

### 4.2. Kimlik Doğrulama & Oturum (US-02, İOG-11, İOG-12)
| Yöntem | Yol | Yetki | Başarı Kodu | Hata Kodları | Açıklama / Gereksinim |
|---|---|---|---|---|---|
| `POST` | `/api/v1/auth/login` | Açık | `200` | `400`, `401` (hatalı şifre), `403` (pasif hesap veya 15 dk kilitli) | E-posta + şifre girişi; 5 ardışık hatada 15 dk kilit |
| `POST` | `/api/v1/auth/logout` | Oturumlu | `200` | `401` | Oturumu sunucu tarafında geçersiz kılar (`oturum_versiyonu++`) |
| `GET` | `/api/v1/auth/me` | Oturumlu | `200` | `401`, `403` | Aktif kullanıcı profili ve rolü |
| `POST` | `/api/v1/auth/invite/accept` | Açık (Token) | `200` | `400` (zayıf şifre), `404` (geçersiz token), `409` (süresi dolmuş / kullanılmış) | 7 günlük tek kullanımlık davetle ilk şifre belirleme (`>=8` & `>=1` rakam) ve hesabı etkinleştirme |
| `POST` | `/api/v1/auth/password-reset/request` | Açık | `200` | `400` | `"Şifremi unuttum"` — Mailpit üzerinden tek kullanımlık sıfırlama bağlantısı gönderir |
| `POST` | `/api/v1/auth/password-reset/confirm` | Açık (Token) | `200` | `400`, `404`, `409` | Tek kullanımlık token ile şifre sıfırlama ve kilit sıfırlama |

### 4.3. Profil (US-02, US-12 — Ekran 11)
| Yöntem | Yol | Yetki | Başarı Kodu | Hata Kodları | Açıklama / Gereksinim |
|---|---|---|---|---|---|
| `GET` | `/api/v1/profile` | Oturumlu | `200` | `401` | Ad-soyad, e-posta (kilitli), telefon, bildirim anahtarları |
| `PATCH` | `/api/v1/profile` | Oturumlu | `200` | `400`, `401`, `403` (`eposta` değiştirme girişimi reddedilir) | Ad-soyad, telefon, `atama_bildirimi_acik`, `teslim_bildirimi_acik` güncelleme |
| `POST` | `/api/v1/profile/change-password` | Oturumlu | `200` | `400`, `401` (mevcut şifre yanlış) | Şifre değiştirme (`>=8` karakter, `>=1` rakam) |

### 4.4. Ekip & Davet Yönetimi (US-01, US-04, Tablo 3.3 — Ekran 12)
| Yöntem | Yol | Yetki | Başarı Kodu | Hata Kodları | Açıklama / Gereksinim |
|---|---|---|---|---|---|
| `GET` | `/api/v1/team/users` | Yönetici | `200` | `401`, `403` | Tüm kullanıcıları (aktif/pasif) ve rollerini listeler |
| `PATCH` | `/api/v1/team/users/{user_id}` | Yönetici | `200` | `400`, `401`, `403`, `404`, `409` (e-posta çakışması) | E-posta ve kurum rolü (`Yonetici` / `Standart`) düzenleme |
| `POST` | `/api/v1/team/users/{user_id}/deactivate` | Yönetici | `200` | `401`, `403`, `404`, `409` (kendi hesabı / son yönetici) | Kullanıcıyı pasif yapar (`aktif_mi = false`), kayıtlar korunur |
| `POST` | `/api/v1/team/users/{user_id}/reactivate` | Yönetici | `200` | `401`, `403`, `404`, `409` (zaten aktif) | Pasif hesabı yeniden açar (`aktif_mi = true`) |
| `GET` | `/api/v1/team/invites` | Yönetici | `200` | `401`, `403` | Tüm davet kayıtları (`Bekliyor`, `Kabul Edildi`, `Suresi Doldu`, `Gonderilemedi`) |
| `POST` | `/api/v1/team/invites` | Yönetici | `201` (SMTP hatasında da `201` + `durum: "Gonderilemedi"`, `"Tekrar Gönder"` seçeneği) | `400`, `401`, `403`, `409` (aktif kullanıcı: `"Bu kullanıcı zaten ekipte"`; pasif kullanıcı: `"Hesabı yeniden aç"` önerisi; etkin/bekleyen davet mevcut) | 7 günlük davet oluşturur ve Mailpit üzerinden gönderir; SMTP hatasında 500 dönmez, `Gonderilemedi` kaydedip `201` döner |
| `POST` | `/api/v1/team/invites/{invite_id}/resend` | Yönetici | `200` | `401`, `403`, `404`, `409` (kabul edilmiş/süresi dolmuş) | `Gonderilemedi` veya `Bekliyor` daveti `"Tekrar Gönder"` |

### 4.5. Projeler & Proje Üyeleri (US-03, US-04, US-15, Tablo 3.1 — Ekran 2, 3, 4, 8)
| Yöntem | Yol | Yetki | Başarı Kodu | Hata Kodları | Açıklama / Gereksinim |
|---|---|---|---|---|---|
| `GET` | `/api/v1/projects` | Oturumlu | `200` | `401` | Sistemdeki tüm projeler (`"Üyesin"` / `"İzleyicisin"` etiketi, sütun sayıları) + `"X iş seni bekliyor"` özeti |
| `POST` | `/api/v1/projects` | Yönetici | `201` | `400` (`"Proje başlığı zorunludur"`), `401`, `403` | Yeni proje (iş emri) oluşturur; sabit 3 sütun sırası varsayılanla başlar |
| `GET` | `/api/v1/projects/{project_id}` | Oturumlu | `200` | `401`, `404` | Proje künyesi, `sutun_sirasi`, etkin üyeler + görev alanları, kullanıcının rolü |
| `PATCH` | `/api/v1/projects/{project_id}` | Yönetici | `200` | `400`, `401`, `403`, `404`, `409` (arşivli proje) | Proje başlığı ve amaç/konu güncelleme |
| `PATCH` | `/api/v1/projects/{project_id}/columns-order` | Yönetici | `200` | `400` (sabit 3 sütun adı dışında değer), `401`, `403`, `404`, `409` | Sabit 3 sütunun görünüm sırasını değiştirir + Realtime yayın |
| `POST` | `/api/v1/projects/{project_id}/archive` | Yönetici | `200` | `401`, `403`, `404`, `409` (zaten arşivli) | Projeyi salt okunur arşive alır (silmez) |
| `POST` | `/api/v1/projects/{project_id}/members` | Yönetici | `201` | `400`, `401`, `403`, `404`, `409` (zaten etkin üye / arşivli proje) | Kullanıcıyı `gorev_alani` ile projeye atar (daha önce çıkarıldıysa yeni satır açar) |
| `DELETE` | `/api/v1/projects/{project_id}/members/{user_id}` | Yönetici | `200` | `401`, `403`, `404`, `409` (arşivli proje) | Üyeyi projeden çıkarır (`ayrilma_tarihi = NOW()`, satır silinmez) |

### 4.6. Proje Notları — Key/Bilgi (US-11, İOG-04 — Ekran 8)
| Yöntem | Yol | Yetki | Başarı Kodu | Hata Kodları | Açıklama / Gereksinim |
|---|---|---|---|---|---|
| `GET` | `/api/v1/projects/{project_id}/notes` | Yönetici / Etkin Proje Üyesi | `200` | `401`, `403` (İzleyici erişemez — RLS + sunucu), `404` | `pgcrypto` ile çözülmüş proje notlarını döner |
| `POST` | `/api/v1/projects/{project_id}/notes` | Yönetici / Etkin Proje Üyesi | `201` | `400` (boş anahtar/bilgi), `401`, `403`, `404`, `409` (arşivli proje) | `pgcrypto` şifreli yeni proje notu ekler |
| `PATCH` | `/api/v1/projects/{project_id}/notes/{note_id}` | Yönetici / Etkin Proje Üyesi | `200` | `400`, `401`, `403`, `404`, `409` | Proje notunu günceller |
| `DELETE` | `/api/v1/projects/{project_id}/notes/{note_id}` | Yönetici / Etkin Proje Üyesi | `200` | `401`, `403`, `404`, `409` | Proje notunu kalıcı olarak siler |

### 4.7. Görev Kartları, Alt Görevler & Yorumlar (US-05..10, US-14, İOG-01, İOG-07..09 — Ekran 3..7)
| Yöntem | Yol | Yetki | Başarı Kodu | Hata Kodları | Açıklama / Gereksinim |
|---|---|---|---|---|---|
| `GET` | `/api/v1/projects/{project_id}/cards` | Oturumlu (RLS) | `200` | `401`, `404` | Pano kartları (`?assignee_id=...` filtresi), alt görev & yorum sayılarıyla |
| `POST` | `/api/v1/projects/{project_id}/cards` | Yönetici / Proje Üyesi | `201` (yeni) / `200` (idempotent tekrar) | `400` (`baslik` > 100, geçmiş `son_tarih`, yetkisiz/pasif `sorumlu_id`), `401`, `403` (İzleyici), `404`, `409` (arşivli proje) | `client_request_id` (UUID) ile idempotent kart oluşturma; `add_to_board: bool = true` (`false` ise `durum='Olusturuldu'`, `sutun=NULL`), atanan kişiye bildirim + Realtime |
| `POST` | `/api/v1/cards/{card_id}/add-to-board` | Yönetici / Proje Üyesi | `200` | `401`, `403` (İzleyici), `404`, `409` (kart `Olusturuldu` değil veya proje arşivli) | `Olusturuldu -> Yapilacak` (`panoya ekle`) geçişini gerçekleştirir ve `sutun='Yapilacak'` atar + Realtime |
| `GET` | `/api/v1/cards/{card_id}` | Oturumlu (RLS) | `200` | `401`, `404` | Kart detayı, `versiyon`, alt görevler, yorumlar ve izin verilen durum geçişleri |
| `PATCH` | `/api/v1/cards/{card_id}` | Yönetici / Proje Üyesi | `200` | `400` (geçersiz/yetkisiz `sorumlu_id` vb.), `401`, `403` (İzleyici), `404`, `409` (`expected_version` uyuşmazlığı — güncel kart döner; arşivli proje/kart) | Başlık, not, sorumlu, saatli son tarih düzenleme (`expected_version` optimistic locking) + Realtime |
| `POST` | `/api/v1/cards/{card_id}/move` | Yönetici / Proje Üyesi | `200` | `400`, `401`, `403` (`"Bu projede sadece görüntüleme yetkiniz var"`), `404`, `409` (yasaklı geçiş: `"Kart önce Devam Ediyor sütununa taşınmalı"`, `expected_version` çakışması — güncel sütun/sıra/durum/versiyon döner, arşivli kart/proje) | İzinli sütun geçişi + kesirli sıra `(ust + alt)/2` + otomatik reindex (`< 1e-6`) + `expected_version` denetimi + Realtime (`<= 500 ms`) |
| `POST` | `/api/v1/cards/{card_id}/claim` | Yönetici / Proje Üyesi | `200` | `401`, `403`, `404`, `409` (`"Bu iş az önce alındı"` + güncel sorumlu adı) | Atomik `"Ben alırım"` (`WHERE id=$1 AND sorumlu_id IS NULL`) + Realtime |
| `POST` | `/api/v1/cards/{card_id}/archive` | Yönetici / Proje Üyesi | `200` | `401`, `403`, `404`, `409` (yalnız `Tamamlandı` arşivlenebilir) | `Tamamlandı -> Arşivlendi` + Realtime |
| `POST` | `/api/v1/cards/{card_id}/restore` | Yönetici / Proje Üyesi | `200` | `401`, `403`, `404`, `409` (yalnız `Arşivlendi` geri alınabilir) | `Arşivlendi -> Tamamlandı` (`"Geri al"`) + Realtime |
| `DELETE` | `/api/v1/cards/{card_id}` | Yönetici / Proje Üyesi | `200` | `401`, `403`, `404`, `409` (`Devam Ediyor` ve `Tamamlandı` doğrudan silinemez) | Yalnızca `Olusturuldu`, `Yapilacak`, `Arsivlendi` kartları kalıcı siler (alt görev, yorum, bildirim CASCADE) |
| `POST` | `/api/v1/cards/{card_id}/subtasks` | Yönetici / Proje Üyesi | `201` | `400` (boş başlık), `401`, `403`, `404`, `409` | Yeni alt görev ekler |
| `PATCH` | `/api/v1/subtasks/{subtask_id}` | Yönetici / Proje Üyesi | `200` | `400`, `401`, `403`, `404`, `409` | Alt görev başlığı veya `tamamlandi_mi` işaretleme |
| `DELETE` | `/api/v1/subtasks/{subtask_id}` | Yönetici / Proje Üyesi | `200` | `401`, `403`, `404`, `409` | Alt görev silme |
| `POST` | `/api/v1/cards/{card_id}/comments` | Yönetici / Proje Üyesi | `201` | `400` (boş veya `> 500` karakter), `401`, `403`, `404`, `409` | Sunucu saatiyle yorum ekler |
| `PATCH` | `/api/v1/comments/{comment_id}` | Yorum Sahibi (Proje Üyesi/Yönetici) | `200` | `400`, `401`, `403` (başkasının yorumu veya İzleyici), `404`, `409` | Yalnızca kendi yorumunu düzenler |
| `DELETE` | `/api/v1/comments/{comment_id}` | Yorum Sahibi (Proje Üyesi/Yönetici) | `200` | `401`, `403` (başkasının yorumu veya İzleyici), `404`, `409` | Yalnızca kendi yorumunu siler |

### 4.8. Arama, Bildirimler & Realtime (US-12, US-13, İOG-01, İOG-02 — Ekran 9, 10)
| Yöntem | Yol | Yetki | Başarı Kodu | Hata Kodları | Açıklama / Gereksinim |
|---|---|---|---|---|---|
| `GET` | `/api/v1/search` | Oturumlu (RLS) | `200` | `400`, `401` | `?q=...&scope=all\|cards\|projects\|archive`; `pg_trgm` GIN ile `< 300 ms` arama |
| `GET` | `/api/v1/notifications` | Oturumlu | `200` | `401` | Kullanıcının hedefli bildirimleri (atama + 24s teslim) ve okunmamış sayacı |
| `PATCH` | `/api/v1/notifications/{notification_id}/read` | Oturumlu (Kendi) | `200` | `401`, `403`, `404` | Tek bildirimi okundu işaretler |
| `POST` | `/api/v1/notifications/read-all` | Oturumlu | `200` | `401` | Kullanıcının tüm bildirimlerini okundu işaretler |
| `POST` | `/api/v1/ws/ticket` | Oturumlu | `200` | `401` | 30 saniye ömürlü, tek kullanımlık WebSocket bağlantı bileti üretir (JWT URL'de taşınmaz) |
| `WS` | `/api/v1/ws/projects/{project_id}` | Oturumlu (İlk mesaj `{"type":"auth","token":"..."}` veya `?ticket=...`) | `101` | `4001` (401), `4003` (403), `4004` (404) | Pano değişikliklerini (`card_created`, `card_moved`, `card_claimed`, `card_updated`, `card_archived`, `card_restored`, `card_deleted`, `columns_reordered`) `<= 500 ms` içinde yayınlar |

---

## 5. Kapsam Sınırı ve Kırmızı Çizgi Doğrulaması
- Açık kayıt ekranı, dosya/video yükleme, renkli etiket, Gantt, genel sohbet, muhasebe, AI atama, çoklu dil, dış bulut/push (FCM/APNs), sütun ekleme/silme/yeniden adlandırma ve 12 ekran dışı yeni ekran **planlanmamıştır ve kodlanmayacaktır**.
- `.env` dosyası asla okunmayacak/commit edilmeyecek; yalnızca `.env.example` kullanılacaktır.
- PostgreSQL `5432` portu `docker-compose.yml` içinde yalnızca `expose` ile iç ağda tutulacaktır.

---

**FAZ 0 Durumu:** TAMAMLANDI.  
**Sonraki Adım:** Denetçi / Kullanıcı onayı ve eksik ortam araçları (`docker`, `flutter`) hakkındaki karar beklendiğinden **FAZ 1'e geçilmeden durulmuştur.**
