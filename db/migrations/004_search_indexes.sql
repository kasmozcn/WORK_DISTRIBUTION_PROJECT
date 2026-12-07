-- 004_search_indexes.sql
-- GorevAkis — Hizli Arama (pg_trgm GIN, IOG-02 < 300 ms) ve Pano Performans Indeksleri

-- pg_trgm GIN indeksleri
CREATE INDEX IF NOT EXISTS idx_gorev_karti_baslik_trgm
    ON gorev_karti USING GIN (baslik gin_trgm_ops);

CREATE INDEX IF NOT EXISTS idx_gorev_karti_not_trgm
    ON gorev_karti USING GIN (not_metni gin_trgm_ops);

CREATE INDEX IF NOT EXISTS idx_proje_baslik_trgm
    ON proje USING GIN (baslik gin_trgm_ops);

CREATE INDEX IF NOT EXISTS idx_proje_amac_trgm
    ON proje USING GIN (amac_konu gin_trgm_ops);

-- Pano, filtreleme, bildirim ve RLS destek indeksleri
CREATE INDEX IF NOT EXISTS idx_gorev_karti_pano_sirali
    ON gorev_karti (proje_id, durum, sutun, sira);

CREATE INDEX IF NOT EXISTS idx_gorev_karti_sorumlu
    ON gorev_karti (sorumlu_id)
    WHERE sorumlu_id IS NOT NULL;

CREATE INDEX IF NOT EXISTS idx_gorev_karti_son_tarih
    ON gorev_karti (son_tarih)
    WHERE son_tarih IS NOT NULL AND arsivlendi_mi = FALSE;

CREATE INDEX IF NOT EXISTS idx_proje_uyesi_kullanici_etkin
    ON proje_uyesi (kullanici_id, proje_id)
    WHERE ayrilma_tarihi IS NULL;

CREATE INDEX IF NOT EXISTS idx_bildirim_kullanici_okunmamis
    ON bildirim (kullanici_id, okundu_mu, olusturma_tarihi DESC);

CREATE INDEX IF NOT EXISTS idx_alt_gorev_kart
    ON alt_gorev (kart_id);

CREATE INDEX IF NOT EXISTS idx_yorum_kart_tarih
    ON yorum (kart_id, tarih ASC);

CREATE INDEX IF NOT EXISTS idx_proje_notu_proje
    ON proje_notu (proje_id);
