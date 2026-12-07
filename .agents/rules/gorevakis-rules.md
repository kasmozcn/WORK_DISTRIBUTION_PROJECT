---
description: GorevAkis BZ 313 gereksinim, guvenlik ve durum makinesi uyum kurallari
globs: "**/*"
alwaysApply: true
---

# GörevAkış Zorunlu Mühendislik Kuralları

## 1. Veri Modeli (Tam 9 Varlık)
Sadece rapordaki 9 varlığı oluştur: `kullanici`, `davet`, `bildirim`, `proje`, `proje_uyesi`, `proje_notu`, `gorev_karti`, `alt_gorev`, `yorum`.
- `kullanici`: `eposta` tekil (yalnızca Yönetici değiştirir), `telefon`, `rol` (`Yonetici` | `Standart`), `aktif_mi`, `atama_bildirimi_acik`, `teslim_bildirimi_acik`. Silinmez, pasif yapılır.
- `proje_uyesi`: Kısmi tekillik indeksi `UNIQUE(proje_id, kullanici_id) WHERE ayrilma_tarihi IS NULL`. Çıkarılan üye silinmez, `ayrilma_tarihi` yazılır; tekrar eklenirse yeni satır açılır.
- `proje`: Sütun adları SABİT (`Yapılacak`, `Devam Ediyor`, `Tamamlandı`). Yönetici yalnızca `sutun_sirasi` görünüm sırasını değiştirir. Silinmez, `arsivlendi_mi = true` ile salt okunur olur.
- `gorev_karti`: `sorumlu_id` NULL olabilir, `not`, `durum`, `sutun` (`Olusturuldu` iken NULL), `sira` (kesirli `DOUBLE PRECISION`), `client_request_id` (`UUID UNIQUE`).
- `proje_notu`: `bilgi` alanı veri tabanında şifreli saklanır; İzleyici rolüne kapalıdır.

## 2. Görev Kartı Durum Makinesi (UI + API + DB Trigger)
İzin verilen geçişler:
- `Olusturuldu` -> `Yapilacak` (`panoya ekle`) | `Silindi` (`sil`)
- `Yapilacak` -> `Devam Ediyor` (`basla`) | `Silindi` (`sil`)
- `Devam Ediyor` -> `Yapilacak` (`birak`) | `Tamamlandi` (`tamamla`)
- `Tamamlandi` -> `Devam Ediyor` (`yeniden ac`) | `Arsivlendi` (`arsivle`)
- `Arsivlendi` -> `Tamamlandi` (`geri yukle`) | `Silindi` (`sil`)
YASAKLI geçişler (`Yapilacak -> Tamamlandi`, `Devam Ediyor -> Silindi`, `Tamamlandi -> Silindi`, `Yapilacak/Devam Ediyor -> Arsivlendi`) 409/422 hatasıyla ve rapordaki Türkçe uyarı mesajlarıyla reddedilir.

## 3. Güvenlik, RLS ve OWASP Kuralları
- Her API isteğinde sırayla: 1) Kimlik doğrulama (401), 2) Sunucu + DB RLS yetkilendirme (403), 3) İş kuralı/çakışma denetimi (400/409).
- SQL sorguları %100 parametreli (f-string / string birleştirme YASAK).
- Parolalar `argon2id` veya `bcrypt` ile özetlenir; 5 ardışık hatalı girişte 15 dk kilit; 30 dk boşta kalmada oturum kapanır.
- PostgreSQL `5432` portu `docker-compose.yml` içinde dışarıya (`ports`) açılmaz, yalnızca iç ağda (`expose`) kalır.
- Hata mesajları asla SQL sorgusu veya stack trace sızdırmaz; "Ne oldu + neden oldu + şimdi ne yapmalı" ilkesine uyar.

## 4. Arayüz Kuralları
- Ekran 7 (`Yeni iş`): Sütun seçimi yalnızca `Yapılacak`tır (Devam Ediyor / Tamamlandı seçtirilemez).
- Ekran 5 (`İşi taşıma`): `Arşivle` YALNIZ `Tamamlandı` kartında, `Sil` YALNIZ `Yapılacak` ve `Arşivlendi` kartında görünür; ikisi aynı anda asla sunulmaz.
- Silme onayı ekranında `Arşivle` düğmesi bulunmaz; kart başlığı, yorum sayısı ve alt görev sayısı gösterilir.
- Gecikme ve rol bilgisi yalnızca renkle verilmez (`! 2 gün gecikti`, `Üyesin`, `İzleyicisin`).
- Dokunma hedefleri `>= 44x44 px`, normal metin kontrastı `>= 4.5:1`, yatay kaydırma 0 (`360x800`, `768x1024`, `1366x768`).