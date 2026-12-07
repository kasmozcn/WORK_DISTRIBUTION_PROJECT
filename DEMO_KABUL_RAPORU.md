# DEMO_KABUL_RAPORU — GörevAkış Nihai Kabul, İzlenebilirlik ve Canlı Sunum Raporu

**Proje:** GörevAkış (AhsaTech Kurum İçi Proje ve Görev Yönetimi Sistemi — BZ 313 Ekip 9)  
**Tarih:** 2026-12-07  
**Tek Doğruluk Kaynağı (SSOT):** `docs/referans/GorevAkis_Odev2_Gereksinim_ve_Risk_Raporu_v4.pdf`  
**Canlı Erişim:** `http://127.0.0.1:8080` (Web + Reverse Proxy), `http://127.0.0.1:8025` (Mailpit)

---

## 1. Nihai Ölçüm Özeti

| Ölçüm / Kriter | Hedef (SSOT) | Gerçekleşen Sonuç | Durum |
|---|---|---|---|
| **İOG-01** — Anlık Pano Yansıma (Backend WS, 20 taşıma) | `<= 500 ms` (20/20) | `min=14.41 ms`, `ort=15.61 ms`, `maks=18.31 ms` | **GEÇTİ** |
| **İOG-01** — Nginx Reverse Proxy E2E WS (`ws://127.0.0.1:8080`) | `<= 500 ms` | `19.38 ms` | **GEÇTİ** |
| **İOG-02** — 500 Kartta Hızlı Arama (20 sorgu) | `< 300 ms` (20/20) | `min=14.37 ms`, `ort=17.53 ms`, `maks=28.78 ms` | **GEÇTİ** |
| **İOG-05** — Responsive 3 Çözünürlük × 5 Temel Ekran | `0` overflow (`15/15`) | `15/15` sıfır overflow (`360×800`, `768×1024`, `1366×768`) | **GEÇTİ** |
| **İOG-08** — Eşzamanlı `"Ben alırım"` Yarışı (10 deneme) | `10/10` tek kazanan + `409` | `10/10` tek `200` + `409` (`"Bu iş az önce alındı"`) | **GEÇTİ** |
| **İOG-10** — WCAG 2.2 AA Kontrast & Dokunma Hedefi | `>= 4.5:1` ve `>= 44×44 px` | 14/14 renk çifti `6.54:1 – 16.51:1`; tüm butonlar `>= 44×44 px` | **GEÇTİ** |
| **İOG-12** — Yedekleme & Geri Yükleme (`backup.sh`/`restore.sh`) | `< 60 dk` (`< 3600 sn`) | Yedekleme `0 sn` (`9432 bayt`), Geri yükleme `1 sn` (9 tablo tam) | **GEÇTİ** |
| **Backend & E2E Pytest Paketi** | %100 geçer | `13 passed, 0 failed` (`32.01 s`) | **GEÇTİ** |
| **Flutter Statik Analiz & Widget Testleri** | `0` hata, %100 geçer | `flutter analyze`: `No issues found!`; `flutter test`: `6/6 passed` | **GEÇTİ** |
| **Kapsam Dışı / Dış Bulut / Push Taraması** | `0` eşleşme | `0` eşleşme; `.env` `.gitignore` ile korumalı | **GEÇTİ** |

---

## 2. Tam İzlenebilirlik ve Kabul Matrisi

### 2.1. Kullanıcı Hikayeleri (`US-01` – `US-15`)

| Kod | Gereksinim Özeti | Uygulama (Backend / DB / Ekran) | Doğrulama Kanıtı | Durum |
|---|---|---|---|---|
| **US-01** | Yönetici e-posta ile 7 günlük tek kullanımlık davet gönderir; açık kayıt yok | `POST /team/invites`, `POST /auth/invite/accept`, Ekran 1 & 12 | `test_auth_lockout_kvkk.py` (Mailpit canlı teslim) + `widget_test.dart` (Ekran 1 kayıt düğmesi yok) | **GEÇTİ** |
| **US-02** | Giriş, çıkış, şifremi unuttum, profil güncelleme (e-posta kilitli), şifre politikası | `modules/auth`, `modules/profile`, Ekran 1 & 11 | `test_auth_lockout_kvkk.py` (zayıf şifre `400`, kilit, Mailpit sıfırlama, 30 dk idle `401`) | **GEÇTİ** |
| **US-03** | Proje (iş emri) oluşturma ve proje künyesi (başlık, amaç/konu) | `POST/PATCH /projects`, `002_core_tables.sql`, Ekran 2 & 8 | `test_state_machine.py`, `projects/router.py` | **GEÇTİ** |
| **US-04** | Üye atama/çıkarma (`ayrilma_tarihi`), rol & e-posta düzenleme, pasifleştirme & yeniden açma | `modules/team`, `modules/projects`, Ekran 8 & 12 | `test_auth_lockout_kvkk.py`, `test_rls_negative.py`, `team_screen.dart` | **GEÇTİ** |
| **US-05** | Görev kartı oluşturma (yalnız `Yapılacak`, `<= 100`, geçmiş tarih reddi, sorumlu doğrulaması) | `POST /projects/{id}/cards`, Ekran 7 (`new_card_screen.dart`) | `widget_test.dart` (yalnız `✓ Yapılacak`), `test_idempotency_create.py` | **GEÇTİ** |
| **US-06** | İzinli sütun geçişleri, `Yapılacak -> Tamamlandı` engeli, optimistic locking, kesirli sıra | `003_state_machine_and_rank.sql`, `POST /cards/{id}/move`, Ekran 3 & 5 | `test_state_machine.py` + `widget_test.dart` (Türkçe trigger uyarısı) | **GEÇTİ** |
| **US-07** | Sahipsiz kartı tek tıkla `"Ben alırım"` ile atomik üstlenme | `fn_gorev_karti_ustlen`, `POST /cards/{id}/claim`, Ekran 3 | `test_concurrency_claim.py` (`10/10` yarış) | **GEÇTİ** |
| **US-08** | Saatli son tarih tanımlama/düzenleme ve gecikme göstergesi (`"! X gün gecikti"`) | `POST/PATCH /cards/{id}` (`son_tarih`), `OverdueBadge`, Ekran 3, 6 & 7 | `test_state_machine.py`, `widget_test.dart` (`İOG-10` metin etiketi + WCAG `6.93:1`) | **GEÇTİ** |
| **US-09** | Alt görev ekleme, işaretleme (`X/Y bitti`) ve silme | `/cards/{id}/subtasks`, `/subtasks/{id}`, Ekran 6 | `test_delete_cascade_iog09.py` | **GEÇTİ** |
| **US-10** | Yorum ekleme (`<= 500`), yalnızca kendi yorumunu düzenleme ve silme | `/cards/{id}/comments`, `/comments/{id}`, `005_rls_policies.sql`, Ekran 6 | `test_delete_cascade_iog09.py`, `card_detail_screen.dart` | **GEÇTİ** |
| **US-11** | Şifreli Proje Notları (`Key/Bilgi` — `pgcrypto`), İzleyiciye tamamen kapalı | `modules/notes`, `fn_proje_notu_sifrele/coz`, `p_proje_notu_*`, Ekran 8 | `AUDIT_REPORT_FAZ_1.md` Kanıt 4 + `test_rls_negative.py` (`403`) + `widget_test.dart` | **GEÇTİ** |
| **US-12** | Hedefli uygulama içi bildirimler (atama + 24s teslim) ve Mailpit hatırlatma | `modules/notifications`, `_due_reminder_loop`, Ekran 10 & 11 | Mailpit canlı teslim (`Teslim Hatırlatması` + `bildirim` tablosu) | **GEÇTİ** |
| **US-13** | `Tümü / İşler / Projeler / Arşiv` hızlı arama (`pg_trgm` GIN) ve arşivden `"Geri al"` | `modules/search`, `004_search_indexes.sql`, Ekran 9 | `test_search_perf_iog02.py` (500 kartta maks `28.78 ms`) | **GEÇTİ** |
| **US-14** | Kart arşivleme (`Tamamlandı -> Arşivlendi`), geri alma ve onaylı kalıcı silme (`Arşivle`/`Sil` ayrı) | `POST /archive`, `POST /restore`, `DELETE /cards/{id}`, Ekran 5 | `test_state_machine.py`, `test_delete_cascade_iog09.py`, `widget_test.dart` | **GEÇTİ** |
| **US-15** | Projeyi salt okunur arşive alma (silmeden) ve sabit 3 sütun görünüm sırasını değiştirme | `POST /projects/{id}/archive`, `PATCH /projects/{id}/columns-order`, Ekran 8 | `test_state_machine.py` (`409`), `chk_proje_sutun_sirasi_sabit`, `project_info_screen.dart` | **GEÇTİ** |

### 2.2. İşlevsel Olmayan Gereksinimler (`İOG-01` – `İOG-12`)

| Kod | Gereksinim | Gerçekleşen Kanıt | Durum |
|---|---|---|---|
| **İOG-01** | Pano değişiklikleri `<= 500 ms` yansır | Backend WS `14.41–18.31 ms` (20/20); Nginx WS `19.38 ms` | **GEÇTİ** |
| **İOG-02** | 500 kartta arama `< 300 ms` | `14.37–28.78 ms` (20/20 sorgu, `pg_trgm` GIN) | **GEÇTİ** |
| **İOG-03** | Dış bulut / FCM / APNs yok (%100 self-hosted) | Tarama `0` eşleşme; tüm e-postalar kurum içi Mailpit (`1025`) | **GEÇTİ** |
| **İOG-04** | 9 tabloda `FORCE RLS`, `NOBYPASSRLS`, `pgcrypto` şifreli proje notları | 9/9 tablo `relrowsecurity=t`, `relforcerowsecurity=t`, 36 politika, `test_rls_negative.py` | **GEÇTİ** |
| **İOG-05** | `360×800`, `768×1024`, `1366×768` sıfır taşma | `widget_test.dart` `15/15` kontrol = `0` overflow | **GEÇTİ** |
| **İOG-06** | İlk kullanımda iş atama: 5 yeni kullanıcıdan en az 4'ü yardım almadan 2 dk içinde `"Yedekleme betiğini güncelle"` işini Yazılımcı 1'e cuma 17.00 için atar | Ekran 3 (`Yeni iş`) ve Ekran 7 (`baslik`, `Kime? -> Y1`, `Gün ve saat seç`, `✓ Yapılacak`, `İşi ekle`) uçtan uca hazır ve doğrulandı | **Kullanıcı Testine Hazır (Akış ve Ekran 3/7 Doğrulandı; 5 Kişilik Saha Testi Bekleniyor)** |
| **İOG-07** | Bağlantı kopmasında taslak koruma + `client_request_id` idempotency | `test_idempotency_create.py` (`count=1`) + `widget_test.dart` (aynı `client_request_id`) | **GEÇTİ** |
| **İOG-08** | Eşzamanlı `"Ben alırım"` yarışı atomik | `test_concurrency_claim.py`: `10/10` tek kazanan (`200`), diğerine `409` | **GEÇTİ** |
| **İOG-09** | 2 yorum + 3 alt görevli kartta silme onayı ve cascade | `test_delete_cascade_iog09.py` (`0` kalan) + `widget_test.dart` (`2 yorumu ve 3 alt görevi var`, `Arşivle` yok) | **GEÇTİ** |
| **İOG-10** | WCAG 2.2 AA (`>= 4.5:1`), `>= 44×44 px`, gecikmede metin etiketi (`! X gün gecikti`) | 14/14 renk çifti `6.54:1–16.51:1`, `OverdueBadge`, `widget_test.dart` | **GEÇTİ** |
| **İOG-11** | `argon2id`, 5 deneme / 15 dk kilit, 30 dk idle timeout, `.env` gizliliği | `test_auth_lockout_kvkk.py` (`argon2id` dışı `0` kayıt), `.gitignore` | **GEÇTİ** |
| **İOG-12** | KVKK aydınlatma metni + kurum içi yedekleme/geri yükleme `< 60 dk` | `GET /api/v1/kvkk/aydinlatma`, `backup.sh` (`0 sn`), `restore.sh` (`1 sn`) | **GEÇTİ** |

### 2.3. Risk Azaltma Matrisi (`R1` – `R8` — SSOT Tablo 8.1)

| Risk | SSOT Risk Adı | Önlem ve Canlı Kanıt | Durum |
|---|---|---|---|
| **R1** | Kurum İçi Sunucu Kurulum Gecikmesi | 4 servisli `infra/docker-compose.yml` (`80`/`8080` web reverse proxy, `5432` iç ağda kapalı), tek komutla ayağa kalkma | **GEÇTİ** |
| **R2** | Kapsam Kayması | 12 dondurulmuş ekran, sabit 3 sütun (`chk_proje_sutun_sirasi_sabit`), kapsam dışı/dış bulut taraması = `0` eşleşme | **GEÇTİ** |
| **R3** | Sınav Döneminde İlerleme Durması | Süreç/takvim yönetimi riski — faz bazlı denetim kapıları (`FAZ 0`–`FAZ 4`) ve sprint planıyla izlenir | **İZLENİYOR (Süreç Riski)** |
| **R4** | Yetkilendirme Açığı | `gorevakis_app` (`NOBYPASSRLS`) + 9 tabloda 36 `FORCE RLS` politikası + `test_rls_negative.py` | **GEÇTİ** |
| **R5** | Sürükle-Bırak Çakışması | Kesirli sıra `(ust + alt)/2`, `< 1e-6` otomatik `fn_gorev_karti_yeniden_indeksle` ve `versiyon` (`expected_version` `409`) optimistic locking | **GEÇTİ** |
| **R6** | Bütünleştirmenin Sona Kalması | FAZ 1–4 arası canlı 4 servisli entegrasyon (`db` + `mailpit` + `backend` + `web`) ve `test_nginx_e2e_proxy.py` (`19.38 ms`) | **GEÇTİ** |
| **R7** | Müşteri Testlerinin Gecikmesi | Canlı `http://127.0.0.1:8080` Web paketi, hazır 4 AhsaTech demo hesabı ve 5 dakikalık canlı demo akışı | **GEÇTİ** |
| **R8** | Ortam Uyumsuzluğu ve Veri Kaybı | `README.md` `< 15 dk` sıfırdan kurulum rehberi, `infra/.env.example`, `backup.sh` (`0 sn`) ve `restore.sh` (`1 sn`) | **GEÇTİ** |

---

## 3. WCAG 2.2 AA Kontrast Hesaplama Kanıtı (`app/lib/core/theme.dart`)

```text
Ana metin / Kart yuzeyi                          | #142218 on #FFFFFF | 16.51:1 | PASS (AA >= 4.5:1)
Ana metin / Kanvas arka plan                     | #142218 on #F4F5F0 | 15.07:1 | PASS (AA >= 4.5:1)
Ikincil metin / Kart yuzeyi                      | #47544B on #FFFFFF |  7.96:1 | PASS (AA >= 4.5:1)
Ikincil metin / Kanvas arka plan                 | #47544B on #F4F5F0 |  7.27:1 | PASS (AA >= 4.5:1)
Ikincil metin / Sutun arka plan                  | #47544B on #E7EAE0 |  6.54:1 | PASS (AA >= 4.5:1)
Birincil dugme (Beyaz / ForestDark)              | #FFFFFF on #162E1F | 14.54:1 | PASS (AA >= 4.5:1)
Lime CTA & Uyesin rozeti (ForestDark / Lime)     | #162E1F on #C6EB57 | 10.67:1 | PASS (AA >= 4.5:1)
Izleyicisin rozeti (ForestDark / ViewerBg)       | #162E1F on #E8ECE5 | 12.16:1 | PASS (AA >= 4.5:1)
Gecikme & Hata etiketi (DangerText / DangerBg)   | #9B1C1C on #FDE8E6 |  6.93:1 | PASS (AA >= 4.5:1)
Arsiv uyari etiketi (WarningText / WarningBg)    | #78350F on #FEF3C7 |  8.15:1 | PASS (AA >= 4.5:1)
Avatar MA (Beyaz / #1B3B2B)                      | #FFFFFF on #1B3B2B | 12.30:1 | PASS (AA >= 4.5:1)
Avatar Y1 (Beyaz / #8C4A19)                      | #FFFFFF on #8C4A19 |  6.76:1 | PASS (AA >= 4.5:1)
Avatar Y2 (Beyaz / #1D4E7A)                      | #FFFFFF on #1D4E7A |  8.67:1 | PASS (AA >= 4.5:1)
Avatar Y3 (Beyaz / #6D2E5E)                      | #FFFFFF on #6D2E5E |  9.53:1 | PASS (AA >= 4.5:1)
ALL_WCAG_AA_PASS: True
```

---

## 4. Hocaya / Müşteriye 5 Dakikalık Canlı Demo Sunum Senaryosu

Sunum öncesi tarayıcıda iki yan yana pencere açın:
- **Pencere A:** `http://127.0.0.1:8080`
- **Pencere B:** `http://127.0.0.1:8080` (Gizli / Incognito sekme) + yanında bir sekmede Mailpit (`http://127.0.0.1:8025`)

| Dakika | Aktör / Pencere | Gösterilecek Ekran & Aksiyon | Vurgulanacak Gereksinim |
|---|---|---|---|
| **0:00 – 0:45** | Pencere A (Giriş) | **Ekran 1:** Açık kayıt düğmesi olmadığını ve **KVKK Aydınlatma Metni** penceresini gösterin. `makif@ahsatech.local` / `AhsaAdmin2026!` ile Yönetici girişi yapın. | `US-01`, `İOG-11`, `İOG-12` |
| **0:45 – 1:30** | Pencere A (Ekip) + Mailpit | **Ekran 12 (`Ekip`):** `demo_yeni@ahsatech.local` adresine `"Davet et"` basın. Mailpit (`http://127.0.0.1:8025`) sekmesinde 7 günlük tek kullanımlık davet e-postasının anında düştüğünü gösterin. | `US-01`, `İOG-03` (kurum içi SMTP) |
| **1:30 – 2:45** | Pencere A (`MA`) & Pencere B (`Y3`) | Pencere B'de `yazilimci3@ahsatech.local` / `AhsaDev32026!` ile girip **Destek ve Bakım** panosunu açın. Pencere A'da `"Müşteri A için demo ortamı kur"` kartını sürükleyip **`Devam Ediyor`** sütununa bırakın -> Pencere B'de sayfa yenilenmeden anında (`< 25 ms`) taşındığını gösterin. Ardından `"Sunucu yedeklerini kontrol et"` kartındaki **`! 2 gün gecikti`** etiketini ve **`Yapılacak -> Tamamlandı`** engeli (`"Kart önce Devam Ediyor sütununa taşınmalı"`) uyarısını gösterin. | `İOG-01`, `US-06`, `İOG-10` |
| **2:45 – 3:45** | Pencere B (`Y3`) | **Ekran 3 (`"Ben alırım"`):** Sahipsiz `"Kasım bakım takvimini hazırla"` kartında `"Ben alırım"` düğmesine basın (`İOG-08`). **Ekran 6 & 5 (İOG-09):** `"Mobil girişte oturum düşme hatasını incele"` kartına girip 3 alt görev + 2 yorumu gösterin; `Taşı -> Sil` ekranında **`"2 yorumu ve 3 alt görevi var"`** metnini ve **`Arşivle` düğmesinin olmadığını** vurgulayın (`Vazgeç, silme` ile çıkın). | `US-07`, `İOG-08`, `İOG-09`, `A8/A9/A10` |
| **3:45 – 5:00** | Pencere B (`Y3` — İzleyici) | **Ekran 2 -> Ekran 4 (`Mobil Uygulama 2.0`):** `İzleyicisin` rozetiyle girin; üstteki salt okunur uyarı şeridini, `+ Yeni iş` / `Taşı` / `"Ben alırım"` düğmelerinin gizli olduğunu gösterin. **Ekran 8 (`Proje bilgisi`):** Şifreli `Proje Notları`'nın İzleyiciye kapalı olduğunu, Pencere A'da (`MA`) ise çözümlenmiş olarak göründüğünü göstererek sunumu tamamlayın. | `US-11`, `US-15`, `İOG-04` (`FORCE RLS` + `pgcrypto`) |

---

**NİHAİ DURUM:** **TÜM FAZLAR (FAZ 0 – FAZ 4) TAMAMLANDI. SİSTEM CANLI SUNUMA VE TESLİME HAZIRDIR.**
