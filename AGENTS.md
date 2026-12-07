# GörevAkış — AGENTS.md (Bağlam Haritası ve Tek Doğruluk Kaynağı)

## Proje Kimliği
- **Ad:** GörevAkış (AhsaTech Kurum İçi Proje ve Görev Yönetimi Sistemi — BZ 313 Ekip 9)
- **Tek Doğruluk Kaynağı (SSOT):** `docs/referans/GorevAkis_Odev2_Gereksinim_ve_Risk_Raporu_v4.pdf`
- **Geliştirme Modeli:** Modüler Monolit + Docker Compose (100% self-hosted, dış bulut/push YASAK).

## Dizin Haritası
- `infra/` — `docker-compose.yml`, `.env.example`, `scripts/backup.sh`, `scripts/restore.sh`
- `db/migrations/` — Sıralı SQL şema, RLS politikaları, durum makinesi trigger'ları, `pgcrypto`, indeksler
- `db/seed/` — Demo verisi (AhsaTech 4 kullanıcı, 3 proje, örnek kartlar) + 500 kartlık performans testi seed'i
- `backend/` — Modüler API + Realtime (Auth/Lockout, Davet, Proje, Kart, Bildirim, Arama)
- `app/` — Flutter (Web + Mobile responsive) — Dondurulmuş 12 ekran + hata/onay/boş durum görünümleri
- `tests/` — RLS negatif rol testleri, durum makinesi testleri, eşzamanlılık (`İOG-08`), idempotency (`İOG-07`), gecikme (`İOG-01`, `İOG-02`)

## Kesin Kırmızı Çizgiler
1. `.env` dosyasını asla okuma/commit etme; yalnızca `.env.example` kullan.
2. Kapsam dışı özellikleri (açık kayıt, dosya/video yükleme, renkli etiket, Gantt, genel sohbet, AI atama, çoklu dil, dış push FCM/APNs, 3. parti bulut) ASLA ekleme.
3. Yeni ekran icat etme; tüm görünümler onaylı 12 ekran ve onların hata/onay/boş durumlarıdır.
4. Her faz sonunda `AUDIT_REPORT_FAZ_<N>.md` üret ve kullanıcı/Denetçi onayını beklemeden sonraki faza geçme.