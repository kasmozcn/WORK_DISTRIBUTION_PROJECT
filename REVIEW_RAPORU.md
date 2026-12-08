# GörevAkış — Code Review Raporu

**İncelenen bölümler:** Backend (FastAPI), veritabanı (şema, trigger'lar, RLS), altyapı (Docker, Nginx), Flutter istemci

## Özet

| No | Önem | Bulgu |
|---|---|---|
| B1 | 🔴 Yüksek | Şifre değişince diğer oturumlar kapanmıyor |
| B2 | 🔴 Yüksek | Repoda varsayılan JWT anahtarı var |
| B3 | 🟠 Orta | Kart taşırken haksız 409 hatası |
| B4 | 🟠 Orta | RLS: kullanıcı kendi rolünü yükseltebiliyor |
| B5 | 🟠 Orta | RLS: parola özetleri herkese açık |
| B6 | 🟠 Orta | RLS: başkası adına bildirim eklenebiliyor |
| B7 | 🟠 Orta | İstemci WebSocket'e yeniden bağlanmıyor |
| B8 | 🟠 Orta | WebSocket yetkisi yalnızca bağlanırken kontrol ediliyor |
| B9 | 🟡 Düşük | Kart güncellemede geçmiş tarih kabul ediliyor |
| B10 | 🟡 Düşük | Giriş ekranı hesabın varlığını sızdırıyor |
| B11 | 🟡 Düşük | Hatırlatma döngüsü hataları gizliyor |
| B12 | 🟡 Düşük | Davet e-postası kayıttan önce gönderiliyor |
| B13 | 🟡 Düşük | Realtime yalnızca tek süreçte çalışıyor |
| B14 | 🟡 Düşük | README'de merge conflict işaretleri var |

B1, B3, B4, B5, B6 ve B9 çalışan sistemde tekrar üretilerek doğrulandı.

---

## Bulgular

### B1 — Şifre değişince diğer oturumlar kapanmıyor
`backend/app/modules/profile/router.py:104`
Şifre değiştirildikten sonra eski token'lar 12 saat boyunca geçerli kalmaya devam ediyor. (Şifre sıfırlama akışı ise oturumları doğru şekilde kapatıyor.)
**Öneri:** `oturum_versiyonu` değerini artırın ve kullanıcıya yeni bir token döndürün.

### B2 — Repoda varsayılan JWT anahtarı var
`backend/app/config.py:32`, `infra/docker-compose.yml:65`
`.env` dosyası yoksa uygulama, repoda açıkça yazılı olan anahtarla çalışıyor. Bu anahtarı bilen herkes geçerli token üretebilir. Şifreleme anahtarı ve veritabanı parolaları için de aynı durum geçerli.
**Öneri:** Varsayılan değerleri kaldırın. Değer tanımlı değilse uygulama açılmasın.

### B3 — Kart taşırken haksız 409 hatası
`db/migrations/003_state_machine_and_rank.sql:278`, `backend/app/modules/cards/router.py:603`
Kartların sırası yeniden düzenlenirken sütundaki bütün kartların sürüm numarası artıyor. Bu yüzden geçerli bir taşıma işlemi "VERSION_CONFLICT" hatasıyla reddediliyor.
**Öneri:** Yalnızca sıra değiştiğinde sürüm numarası artırılmasın.

### B4 — RLS: kullanıcı kendi rolünü yükseltebiliyor
`db/migrations/005_rls_policies.sql:121`
Politika, kullanıcının kendi satırındaki tüm kolonları değiştirmesine izin veriyor; `rol` ve `aktif_mi` da buna dahil. API bu alanları açmıyor, ama veritabanı katmanı bunu engellemiyor.
**Öneri:** Güncelleme yetkisini yalnızca profil alanlarıyla (ad, telefon, bildirim tercihleri) sınırlayın.

### B5 — RLS: parola özetleri herkese açık
`db/migrations/005_rls_policies.sql:112`
Her aktif kullanıcı, diğer kullanıcıların parola özetlerini ve şifre sıfırlama token özetlerini okuyabiliyor.
**Öneri:** Bu kolonlara okuma yetkisini kaldırın ya da hassas alanları içermeyen bir view kullanın.

### B6 — RLS: başkası adına bildirim eklenebiliyor
`db/migrations/005_rls_policies.sql:161`
Her aktif kullanıcı, herhangi bir kullanıcı için bildirim oluşturabiliyor.
**Öneri:** Bildirim eklemeyi proje üyeliğine bağlayın.

### B7 — İstemci WebSocket'e yeniden bağlanmıyor
`app/lib/core/ws_client.dart:45`
Bağlantı koptuğunda (sunucu yeniden başlarsa ya da bağlantı 1 saat boşta kalırsa) pano hiçbir uyarı vermeden güncellenmeyi bırakıyor.
**Öneri:** Bağlantı koptuğunda otomatik olarak yeniden bağlanın ve düzenli aralıklarla ping gönderin.

### B8 — WebSocket yetkisi yalnızca bağlanırken kontrol ediliyor
`backend/app/modules/realtime/router.py:63`
Çıkış yapan veya pasife alınan bir kullanıcı, açık bağlantısı üzerinden proje olaylarını almaya devam ediyor.
**Öneri:** Çıkış yapıldığında ya da hesap pasife alındığında kullanıcının açık bağlantılarını kapatın.

### B9 — Kart güncellemede geçmiş tarih kabul ediliyor
`backend/app/modules/cards/router.py:508`
Kart oluştururken geçmiş tarih reddediliyor, ama güncellerken aynı tarih kabul ediliyor.

### B10 — Giriş ekranı hesabın varlığını sızdırıyor
`backend/app/modules/auth/router.py:98`
Yanlış parola girildiğinde bile "hesap pasif" veya "kilitli" mesajı dönüyor. Bu da e-posta adresinin sistemde kayıtlı olduğunu ortaya çıkarıyor.

### B11 — Hatırlatma döngüsü hataları gizliyor
`backend/app/main.py:52`
Hatalar yalnızca debug seviyesinde loglanıyor, bu yüzden üretim ortamında görünmüyor.

### B12 — Davet e-postası kayıttan önce gönderiliyor
`backend/app/modules/team/router.py:316`
Veritabanına kayıt başarısız olursa kullanıcının eline geçersiz bir davet linki geçiyor.

### B13 — Realtime yalnızca tek süreçte çalışıyor
`backend/app/modules/realtime/hub.py`
Bağlantılar ve bilet kayıtları bellekte tutuluyor. Birden fazla worker çalıştırılırsa gerçek zamanlı güncellemeler bozulur.

### B14 — README'de merge conflict işaretleri var
`README.md:1`, `README.md:102`
`<<<<<<< HEAD` ve `>>>>>>> origin/main` satırları dosyada kalmış.

---

## İyi Yapılmış Noktalar

- Bütün tablolarda RLS etkin; uygulama düşük yetkili bir veritabanı rolüyle çalışıyor
- Durum makinesi veritabanı trigger'ı ile zorunlu tutuluyor
- Atomik "Ben alırım" işlemi ve idempotent kart oluşturma
- Argon2id parola özeti, tek kullanımlık tokenlar, hesap kilitleme
- Tüm SQL sorguları parametreli; SQL injection bulunamadı
- Hata mesajları tutarlı ve kullanıcıya ne yapacağını söylüyor
