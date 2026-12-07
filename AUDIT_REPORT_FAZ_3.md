# AUDIT_REPORT_FAZ_3 — Flutter 12 Ekran, Responsive (`İOG-05`), WCAG 2.2 AA (`İOG-10`) ve 4 Servisli Canlı Dağıtım Denetim Raporu

**Proje:** GörevAkış (AhsaTech Kurum İçi Proje ve Görev Yönetimi Sistemi — BZ 313 Ekip 9)  
**Faz:** FAZ 3 (Flutter Web + Mobile — Dondurulmuş 12 Ekran, Hata/Onay/Boş Durumlar, Widget & Responsive Testler, `nginx:alpine` Reverse Proxy)  
**Tarih:** 2026-12-07  
**Tek Doğruluk Kaynağı (SSOT):** `docs/referans/GorevAkis_Odev2_Gereksinim_ve_Risk_Raporu_v4.pdf` + `TASARIM.V1/docs/tasarim/sekil_7_1_ekran_prototipi.png`

---

## 1. Altyapı İyileştirmeleri ve 4 Servisli Yığın

- `infra/docker-compose.yml`: `backend` servisine `/api/v1/health` sağlık kontrolü eklendi; `web` (`nginx:alpine`, `127.0.0.1:8080->80`) servisi `profiles: ["app"]` altına tanımlandı.
- `infra/nginx.conf`: Flutter Web (`app/build/web`) statik dosyalarını sunar; `/api/` ve `/api/v1/ws/` (WebSocket Upgrade) isteklerini iç ağdan `backend:8000`'e reverse proxy yapar (CORS sıfır sorun).
- `backend/app/main.py`: `http://127.0.0.1:8080`, `http://localhost:8080` ve yerel geliştirme portları için CORS yapılandırması doğrulandı.

---

## 2. Dondurulmuş 12 Ekran ve Kritik İş Kuralı Uyum Matrisi (`app/lib/`)

| Ekran | Dosya | Doğrulanan Kritik Kurallar |
|---|---|---|
| **1. Giriş** | `screens/login_screen.dart` | Açık kayıt düğmesi YOK; `Göster` şifre düğmesi; `"Şifremi unuttum"` + tek kullanımlık sıfırlama; `?invite_token` kabul; `"Veriler AhsaTech sunucusunda kalır"` + KVKK Aydınlatma Metni (`İOG-12`); `01 Giriş – hatalı` Türkçe mesaj |
| **2. Projeler** | `screens/projects_screen.dart` | `"X iş seni bekliyor"` özeti; tüm projeler (`"Üyesin"` / `"İzleyicisin"`); Yönetici `"Yeni Proje"` formu; `02 Projeler – boş` görünümü + `"Listeyi yenile"` |
| **3. Proje Panosu** | `screens/board_screen.dart` | Sabit 3 sütun (`sutun_sirasi`); `"Kimin işleri?"` filtresi; `"! X gün gecikti"` metin etiketi (`İOG-10`); `"Ben alırım"`, `Taşı`, sürükle-bırak; bilet tabanlı WebSocket Realtime (`İOG-01`, URL'de JWT yok); `409` çakışma yenileme |
| **4. Pano (İzleyici)** | `screens/board_screen.dart` | Üstte salt okunur uyarı şeridi; `+ Yeni iş`, `Taşı`, sürükle-bırak ve `"Ben alırım"` gizli |
| **5. İşi Taşıma & Silme Onayı** | `screens/move_card_sheet.dart` | **A8/A10:** `Arşivle` yalnız `Tamamlandı`, `Sil` yalnız `Yapılacak`/`Olusturuldu`/`Arsivlendi` (asla birlikte değil); `Yapılacak -> Tamamlandı` engelli + Türkçe uyarı; **İOG-09 / A9:** Silme onayında `"2 yorumu ve 3 alt görevi var"`, yalnız `"İşi sil"` ve `"Vazgeç, silme"` (`Arşivle` YOK) |
| **6. İş Detayı** | `screens/card_detail_screen.dart` | Başlık, not, sorumlu, saatli son tarih, alt görevler (`X/Y bitti`), yorumlar (`<= 500`, yalnız kendi yorumunu silme), İzleyici/arşivli projede düzenleme gizli |
| **7. Yeni İş (+ Bağlantı Koptu)** | `screens/new_card_screen.dart` | **A6/A7:** `"Hangi sütun?"` alanında YALNIZCA `✓ Yapılacak`; **İOG-07:** Form oturumu başına tek `client_request_id` (UUID v4) + `DraftStore` yerel taslak koruması + `"Bağlantı koptu"` uyarısı ve aynı ID ile tekrar gönderim |
| **8. Proje Bilgisi** | `screens/project_info_screen.dart` | Künye, üyeler & görev alanları, Yönetici üye ekleme/çıkarma, sütun sırası değiştirme, proje arşivleme, şifreli `Proje Notları` (İzleyiciye gizli) |
| **9. Arama** | `screens/search_screen.dart` | `Tümü / İşler / Projeler / Arşiv` sekmeleri, boş sonuç bildirimi, arşivli kartta `"Geri al"` (İzleyiciye gizli) |
| **10. Bildirimler** | `screens/notifications_screen.dart` | Hedefli atama & teslim bildirimleri, okunmamış vurgusu, tekil okundu ve `"Hepsini okudum"` |
| **11. Profil** | `screens/profile_screen.dart` | Ad-soyad, telefon, şifre değiştirme, bildirim anahtarları, kilitli (`readOnly`) e-posta + `"Kayıtlı e-postanı sadece yönetici değiştirebilir."` |
| **12. Ekip** | `screens/team_screen.dart` | Yönetici: 7 günlük davet, `Tekrar Gönder`, pasif hesap `"Hesabı yeniden aç"`, pasifleştirme; Standart kullanıcıda `"Davet et"` ve yönetim kontrolleri gizli |

---

## 3. Birebir Terminal Kanıtları

### 3.1. `flutter analyze`

```text
=== 1. flutter analyze ===
Analyzing app...                                                
No issues found! (ran in 7.0s)
```

### 3.2. `flutter test -r expanded` (Ekran 1, 2, 4, 5, 7, İOG-07, İOG-09 & 15/15 Responsive + `>= 44×44`)

```text
=== 2. flutter test ===
00:00 +0: loading C:/gorev_akis/app/test/widget_test.dart
00:00 +0: Ekran 1 (Giris): Kayit ol dugmesi yok ve KVKK aydinlatma metni acilir
00:00 +1: Ekran 2 (Projeler - bos): bos durum metni ve Listeyi yenile gorunur
00:00 +2: Ekran 7 (Yeni is): Yalniz Yapilacak sutunu var + baglanti kopmasinda taslak ve ayni client_request_id korunur (IOG-07)
00:01 +3: Ekran 5 (Isi tasima & Silme onayi): A8/A9/A10 + IOG-09 ayrimi ve 2 yorum 3 alt gorev metni
00:01 +4: Ekran 4 (Izleyici) & Ekran 8: + Yeni is, Tasi, Ben alirim ve Proje Notlari gizli
00:01 +5: IOG-05 & IOG-10 Responsive 15/15 (5 ekran x 3 cozunurluk): 0 overflow ve >= 44x44 dokunma hedefi
00:02 +6: All tests passed!
```

### 3.3. `flutter build web --release`

```text
=== 3. flutter build web --release ===
[1/1] Web SDK                                                       4,6s
Compiling lib\main.dart for the Web...                          
Wasm dry run succeeded. Consider building and testing your application with the `--wasm` flag. See docs for more info: https://docs.flutter.dev/platform-integration/web/wasm
Use --no-wasm-dry-run to disable these warnings.
Font asset "CupertinoIcons.ttf" was tree-shaken, reducing it from 257628 to 844 bytes (99.7% reduction). Tree-shaking can be disabled by providing the --no-tree-shake-icons flag when building your app.
Font asset "MaterialIcons-Regular.otf" was tree-shaken, reducing it from 1645184 to 5060 bytes (99.7% reduction). Tree-shaking can be disabled by providing the --no-tree-shake-icons flag when building your app.
Compiling lib\main.dart for the Web...                             34,2s
√ Built build\web
```

### 3.4. 4 Servisli `docker compose --profile app ps` ve Canlı HTTP `200` Kanıtı

```text
=== docker compose --profile app ps ===
NAME                IMAGE                   COMMAND                  SERVICE   CREATED          STATUS                    PORTS
gorevakis_backend   infra-backend           "uvicorn app.main:ap…"   backend   22 seconds ago   Up 21 seconds (healthy)   127.0.0.1:8000->8000/tcp
gorevakis_db        postgres:16-alpine      "docker-entrypoint.s…"   db        34 minutes ago   Up 34 minutes (healthy)   5432/tcp
gorevakis_mailpit   axllent/mailpit:v1.21   "/mailpit"               mailpit   34 minutes ago   Up 34 minutes (healthy)   127.0.0.1:8025->8025/tcp
gorevakis_web       nginx:alpine            "/docker-entrypoint.…"   web       22 seconds ago   Up 10 seconds (healthy)   127.0.0.1:8080->80/tcp

=== Canli HTTP 200 Dogrulamasi ===
GET / -> 200 len= 2151 has_flutter= True
GET /api/v1/health -> 200 {"status":"ok","db":true}
```

---

## 4. FAZ 3 Kapanış ve Durma Bildirimi

- **FAZ 3 Durumu:** **TAMAMLANDI (`flutter analyze` 0 sorun, `flutter test` 6/6 + 15/15 responsive geçti, `flutter build web --release` başarılı, 4/4 Docker servisi `healthy`, `http://127.0.0.1:8080` canlı HTTP `200`).**
- **Sonraki Adım:** Denetçi / Kullanıcı onayı alınmadan **FAZ 4'e (Uçtan Uca Kabul, Tarayıcı Doğrulaması ve `DEMO_KABUL_RAPORU.md`)** geçilmeyecektir.
