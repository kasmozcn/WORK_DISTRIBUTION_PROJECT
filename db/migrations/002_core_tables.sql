-- 002_core_tables.sql
-- GorevAkis — Tam 9 Varlik Veri Modeli (SSOT Bolum 5.2, Tablo 5.1 + FAZ 0 Revizyonlari)

-- 1. KULLANICI
CREATE TABLE IF NOT EXISTS kullanici (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    ad_soyad VARCHAR(120) NOT NULL CHECK (length(trim(ad_soyad)) > 0),
    eposta VARCHAR(255) NOT NULL UNIQUE CHECK (position('@' IN eposta) > 1),
    telefon VARCHAR(30),
    rol VARCHAR(20) NOT NULL DEFAULT 'Standart' CHECK (rol IN ('Yonetici', 'Standart')),
    aktif_mi BOOLEAN NOT NULL DEFAULT TRUE,
    atama_bildirimi_acik BOOLEAN NOT NULL DEFAULT TRUE,
    teslim_bildirimi_acik BOOLEAN NOT NULL DEFAULT TRUE,
    olusturma_tarihi TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    -- Guvenlik ve oturum alanlari (IOG-11, US-02 — ek tablo acilmadan)
    parola_ozeti TEXT NOT NULL,
    hatali_giris_sayisi INTEGER NOT NULL DEFAULT 0 CHECK (hatali_giris_sayisi >= 0),
    kilit_bitis_tarihi TIMESTAMPTZ,
    son_aktivite_tarihi TIMESTAMPTZ,
    oturum_versiyonu INTEGER NOT NULL DEFAULT 1,
    sifre_sifirlama_token_ozeti TEXT,
    sifre_sifirlama_son_gecerlilik TIMESTAMPTZ
);

-- 2. DAVET
CREATE TABLE IF NOT EXISTS davet (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    davet_eden_id UUID NOT NULL REFERENCES kullanici(id),
    eposta VARCHAR(255) NOT NULL CHECK (position('@' IN eposta) > 1),
    son_gecerlilik TIMESTAMPTZ NOT NULL DEFAULT (NOW() + INTERVAL '7 days'),
    durum VARCHAR(20) NOT NULL DEFAULT 'Bekliyor'
        CHECK (durum IN ('Bekliyor', 'Kabul Edildi', 'Suresi Doldu', 'Gonderilemedi')),
    olusturma_tarihi TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    token_ozeti TEXT NOT NULL
);

-- FAZ 0 Revizyon 3: Ayni e-posta icin eszamanli tek etkin/bekleyen veya gonderilememis davet
CREATE UNIQUE INDEX IF NOT EXISTS uq_davet_aktif_eposta
    ON davet (lower(eposta))
    WHERE durum IN ('Bekliyor', 'Gonderilemedi');

-- 3. PROJE (Is Emri)
CREATE TABLE IF NOT EXISTS proje (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    baslik VARCHAR(150) NOT NULL CHECK (length(trim(baslik)) > 0),
    amac_konu TEXT NOT NULL DEFAULT '',
    sutun_sirasi JSONB NOT NULL DEFAULT '["Yapılacak", "Devam Ediyor", "Tamamlandı"]'::jsonb,
    olusturma_tarihi TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    arsivlendi_mi BOOLEAN NOT NULL DEFAULT FALSE,
    CONSTRAINT chk_proje_sutun_sirasi_sabit CHECK (
        jsonb_typeof(sutun_sirasi) = 'array'
        AND jsonb_array_length(sutun_sirasi) = 3
        AND sutun_sirasi ?& ARRAY['Yapılacak', 'Devam Ediyor', 'Tamamlandı']
    )
);

-- 4. PROJE UYESI (N-N ara varlik; cikarilan uye silinmez, ayrilma_tarihi yazilir)
CREATE TABLE IF NOT EXISTS proje_uyesi (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    proje_id UUID NOT NULL REFERENCES proje(id),
    kullanici_id UUID NOT NULL REFERENCES kullanici(id),
    gorev_alani VARCHAR(150) NOT NULL DEFAULT '',
    atanma_tarihi TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    ayrilma_tarihi TIMESTAMPTZ
);

-- Bir kisinin bir projede ayni anda tek etkin kaydi olur
CREATE UNIQUE INDEX IF NOT EXISTS uq_proje_uyesi_etkin
    ON proje_uyesi (proje_id, kullanici_id)
    WHERE ayrilma_tarihi IS NULL;

-- 5. PROJE NOTU (Key/Bilgi — bilgi alani pgcrypto ile sifreli BYTEA)
CREATE TABLE IF NOT EXISTS proje_notu (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    proje_id UUID NOT NULL REFERENCES proje(id),
    anahtar VARCHAR(150) NOT NULL CHECK (length(trim(anahtar)) > 0),
    bilgi BYTEA NOT NULL,
    olusturma_tarihi TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- 6. GOREV KARTI
CREATE TABLE IF NOT EXISTS gorev_karti (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    proje_id UUID NOT NULL REFERENCES proje(id),
    sorumlu_id UUID REFERENCES kullanici(id),
    baslik VARCHAR(100) NOT NULL CHECK (length(trim(baslik)) > 0 AND length(baslik) <= 100),
    not_metni TEXT NOT NULL DEFAULT '',
    durum VARCHAR(20) NOT NULL DEFAULT 'Olusturuldu'
        CHECK (durum IN ('Olusturuldu', 'Yapilacak', 'Devam Ediyor', 'Tamamlandi', 'Arsivlendi', 'Silindi')),
    sutun VARCHAR(20)
        CHECK (sutun IS NULL OR sutun IN ('Yapilacak', 'Devam Ediyor', 'Tamamlandi')),
    sira DOUBLE PRECISION NOT NULL DEFAULT 1000.0,
    versiyon INTEGER NOT NULL DEFAULT 1 CHECK (versiyon >= 1),
    son_tarih TIMESTAMPTZ,
    olusturma_tarihi TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    arsivlendi_mi BOOLEAN NOT NULL DEFAULT FALSE,
    client_request_id UUID UNIQUE
);

-- 7. ALT GOREV
CREATE TABLE IF NOT EXISTS alt_gorev (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    kart_id UUID NOT NULL REFERENCES gorev_karti(id) ON DELETE CASCADE,
    baslik VARCHAR(200) NOT NULL CHECK (length(trim(baslik)) > 0),
    tamamlandi_mi BOOLEAN NOT NULL DEFAULT FALSE
);

-- 8. YORUM
CREATE TABLE IF NOT EXISTS yorum (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    kart_id UUID NOT NULL REFERENCES gorev_karti(id) ON DELETE CASCADE,
    yazan_id UUID NOT NULL REFERENCES kullanici(id),
    icerik VARCHAR(500) NOT NULL CHECK (length(trim(icerik)) > 0 AND length(icerik) <= 500),
    tarih TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- 9. BILDIRIM
CREATE TABLE IF NOT EXISTS bildirim (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    kullanici_id UUID NOT NULL REFERENCES kullanici(id),
    kart_id UUID NOT NULL REFERENCES gorev_karti(id) ON DELETE CASCADE,
    tur VARCHAR(20) NOT NULL CHECK (tur IN ('atama', 'teslim')),
    mesaj TEXT NOT NULL CHECK (length(trim(mesaj)) > 0),
    okundu_mu BOOLEAN NOT NULL DEFAULT FALSE,
    olusturma_tarihi TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
