-- perf_500_seed.sql
-- GorevAkis — IOG-02 Arama Performansi Testi (< 300 ms) icin 500 Gorev Karti Uretici
-- Not: Yalnizca performans testi ortaminda demo_seed.sql sonrasinda calistirilir.

BEGIN;

SET LOCAL app.seed_mode = 'on';

DO $$
DECLARE
    v_proje_id UUID := '20000000-0000-0000-0000-000000000001'; -- Destek ve Bakim
    v_sorumlular UUID[] := ARRAY[
        '10000000-0000-0000-0000-000000000001'::UUID,
        '10000000-0000-0000-0000-000000000002'::UUID,
        '10000000-0000-0000-0000-000000000003'::UUID,
        '10000000-0000-0000-0000-000000000004'::UUID
    ];
    v_durumlar TEXT[] := ARRAY['Yapilacak', 'Devam Ediyor', 'Tamamlandi', 'Arsivlendi'];
    v_durum TEXT;
    v_sutun TEXT;
    v_sorumlu UUID;
    i INT;
BEGIN
    IF NOT EXISTS (SELECT 1 FROM proje WHERE id = v_proje_id) THEN
        RAISE EXCEPTION 'Once demo_seed.sql yuklenmelidir.';
    END IF;

    -- Tekrar calistirilabilirlik icin onceki perf kartlarini temizle
    DELETE FROM gorev_karti WHERE baslik LIKE 'PERF-500 #% ';

    FOR i IN 1..500 LOOP
        v_durum := v_durumlar[(i % 4) + 1];
        v_sutun := CASE WHEN v_durum = 'Arsivlendi' THEN NULL ELSE v_durum END;
        v_sorumlu := CASE WHEN i % 7 = 0 THEN NULL ELSE v_sorumlular[(i % 4) + 1] END;

        INSERT INTO gorev_karti (
            proje_id,
            sorumlu_id,
            baslik,
            not_metni,
            durum,
            sutun,
            sira,
            son_tarih,
            arsivlendi_mi
        ) VALUES (
            v_proje_id,
            v_sorumlu,
            format('PERF-500 #%s %s gorevi', i,
                CASE (i % 5)
                    WHEN 0 THEN 'yedekleme ve sunucu bakimi'
                    WHEN 1 THEN 'musteri paneli oturum guvenligi'
                    WHEN 2 THEN 'veritabani indeks optimizasyonu'
                    WHEN 3 THEN 'mobil bildirim akisi kontrolu'
                    ELSE 'eposta smtp dagitim dogrulamasi'
                END
            ),
            format('Performans testi ayrintili notu #%s — AhsaTech kurum ici is emri kaydi.', i),
            v_durum,
            v_sutun,
            10000.0 + (i * 100.0),
            NOW() + ((i % 30 - 5) || ' days')::INTERVAL,
            (v_durum = 'Arsivlendi')
        );
    END LOOP;
END
$$;

COMMIT;
