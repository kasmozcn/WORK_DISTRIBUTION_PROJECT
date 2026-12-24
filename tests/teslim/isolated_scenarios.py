"""Geçici veritabanına bağlı ek senaryolar. bash tests/teslim/run-local.sh ile çalıştırın."""

import json
import os
import uuid
from concurrent.futures import ThreadPoolExecutor

import httpx
import psycopg
import pytest
from websockets.sync.client import connect

from tests.conftest import PROJECTS, USERS

pytestmark = pytest.mark.skipif(
    os.environ.get("GA_TEMP_DB") != "yes",
    reason="Yalnızca run-local.sh ile çalıştırın.",
)

ADRES = "http://127.0.0.1:18000/api/v1"
WS_ADRES = "ws://127.0.0.1:18000/api/v1"
VERITABANI = "host=127.0.0.1 port=55439 dbname=gorevakis user=gorevakis_admin"
DESTEK_KARTLARI = "/projects/" + PROJECTS["DESTEK"] + "/cards"
MOBIL_KARTLARI = "/projects/" + PROJECTS["MOBIL"] + "/cards"


# Yardımcılar


def giris(kisi, parola):
    return httpx.post(
        ADRES + "/auth/login",
        json={"eposta": USERS[kisi]["eposta"], "parola": parola},
        trust_env=False,
        timeout=8,
    )


def dogru_giris(kisi):
    return giris(kisi, USERS[kisi]["parola"])


def yanlis_giris(kisi):
    return giris(kisi, "DemoInvalid_45!")


def yanlis_giris_kodu(kisi):
    return yanlis_giris(kisi).status_code


def oturum(kisi):
    jeton = dogru_giris(kisi).json()["access_token"]
    return httpx.Client(
        base_url=ADRES,
        headers={"Authorization": "Bearer " + jeton},
        trust_env=False,
        timeout=8,
    )


class GirisKaydi:
    """Bir kullanıcının hatalı giriş sayacını ve kilidini veritabanından okur, yazar."""

    def __init__(self, db, kisi):
        self.db = db
        self.kimlik = USERS[kisi]["id"]

    def ayarla(self, hatali_giris, kilit_dakikasi):
        self.db.execute(
            "update kullanici set hatali_giris_sayisi = %s,"
            " kilit_bitis_tarihi = now() + %s::int * interval '1 minute' where id = %s",
            (hatali_giris, kilit_dakikasi, self.kimlik),
        )

    def hatali_giris(self):
        return self.db.execute(
            "select hatali_giris_sayisi from kullanici where id = %s", (self.kimlik,)
        ).fetchone()[0]

    def kalan_saniye(self):
        return self.db.execute(
            "select extract(epoch from kilit_bitis_tarihi - now()) from kullanici where id = %s",
            (self.kimlik,),
        ).fetchone()[0]


# Hazırlık


@pytest.fixture
def yonetici():
    with oturum("MA") as istemci:
        yield istemci


@pytest.fixture
def yazilimci1():
    with oturum("Y1") as istemci:
        yield istemci


@pytest.fixture
def y2_kaydi():
    with psycopg.connect(VERITABANI, autocommit=True) as db:
        kayit = GirisKaydi(db, "Y2")
        kayit.ayarla(0, None)
        yield kayit
        kayit.ayarla(0, None)


@pytest.fixture
def kart_istegi():
    return {
        "baslik": "Integration" + uuid.uuid4().hex[:10],
        "sorumlu_id": USERS["Y1"]["id"],
        "client_request_id": str(uuid.uuid4()),
    }


@pytest.fixture
def kart(yonetici, kart_istegi):
    return yonetici.post(DESTEK_KARTLARI, json=kart_istegi).json()


@pytest.fixture
def tasinmis_kart(yazilimci1, kart):
    return yazilimci1.post(
        "/cards/" + kart["id"] + "/move",
        json={"hedef_durum": "Devam Ediyor", "expected_version": kart["versiyon"]},
    )


# Oturum


@pytest.mark.parametrize("yol", ["/auth/me", "/projects"])
def test_giris_yapan_kullanici_erisebilir(yonetici, yol):
    assert yonetici.get(yol).status_code == 200


def test_cikis_yapilan_oturum_yeniden_kullanilamaz(yonetici):
    yonetici.post("/auth/logout")
    assert yonetici.get("/auth/me").status_code == 401


# Kart atama, bildirim ve tekrar gönderim


def test_yeni_kart_olusturulur(yonetici, kart_istegi):
    assert yonetici.post(DESTEK_KARTLARI, json=kart_istegi).status_code == 201


def test_yeni_kart_diger_kullaniciya_websocket_ile_ulasir(yonetici, yazilimci1, kart_istegi):
    bilet = yazilimci1.post("/ws/ticket").json()["ticket"]
    adres = WS_ADRES + "/ws/projects/" + PROJECTS["DESTEK"] + "?ticket=" + bilet
    with connect(adres, proxy=None) as ws:
        ws.recv(timeout=4)  # bağlantı mesajı
        yeni = yonetici.post(DESTEK_KARTLARI, json=kart_istegi).json()
        olay = json.loads(ws.recv(timeout=4))
    assert (olay["type"], olay["card"]["id"]) == ("card_created", yeni["id"])


def test_ayni_istek_tekrarlaninca_ayni_kart_doner(yonetici, kart, kart_istegi):
    tekrar = yonetici.post(DESTEK_KARTLARI, json=kart_istegi)
    assert (tekrar.status_code, tekrar.json()["id"]) == (200, kart["id"])


def test_ayni_istek_tekrarlaninca_ikinci_kart_olusmaz(yonetici, kart, kart_istegi):
    yonetici.post(DESTEK_KARTLARI, json=kart_istegi)
    bulunan = yonetici.get("/search", params={"q": kart["baslik"]}).json()["cards"]
    assert len(bulunan) == 1


def test_ayni_istek_tekrarlaninca_tek_bildirim_gider(yonetici, yazilimci1, kart, kart_istegi):
    yonetici.post(DESTEK_KARTLARI, json=kart_istegi)
    assert yazilimci1.get("/notifications").text.count(kart["id"]) == 1


# Kart taşıma ve sürüm çakışması


def test_kart_tasininca_surumu_artar(kart, tasinmis_kart):
    assert tasinmis_kart.json()["versiyon"] > kart["versiyon"]


def test_eski_surumle_tasima_reddedilir(yonetici, kart, tasinmis_kart):
    yanit = yonetici.post(
        "/cards/" + kart["id"] + "/move",
        json={"hedef_durum": "Tamamlandi", "expected_version": kart["versiyon"]},
    )
    assert (yanit.status_code, yanit.json()["code"]) == (409, "VERSION_CONFLICT")


def test_reddedilen_tasima_karti_degistirmez(yonetici, kart, tasinmis_kart):
    yonetici.post(
        "/cards/" + kart["id"] + "/move",
        json={"hedef_durum": "Tamamlandi", "expected_version": kart["versiyon"]},
    )
    assert yonetici.get("/cards/" + kart["id"]).json()["durum"] == "Devam Ediyor"


# İzleyici yetkisi


def test_izleyici_panoyu_gorebilir(yazilimci1):
    assert yazilimci1.get(MOBIL_KARTLARI).status_code == 200


def test_izleyici_kart_ekleyemez(yazilimci1):
    yanit = yazilimci1.post(MOBIL_KARTLARI, json={"baslik": "ViewerCheck"})
    assert (yanit.status_code, yanit.json()["code"]) == (403, "VIEWER_FORBIDDEN")


def test_izleyicinin_reddedilen_karti_kaydedilmez(yonetici, yazilimci1):
    yazilimci1.post(MOBIL_KARTLARI, json={"baslik": "ViewerCheck"})
    assert "ViewerCheck" not in yonetici.get(MOBIL_KARTLARI).text


# Hesap kilidi


@pytest.mark.parametrize(
    "onceki_hata, beklenen_kod, beklenen_sayac",
    [(0, 401, 1), (1, 401, 2), (2, 401, 3), (3, 401, 4), (4, 403, 5)],
)
def test_hesap_besinci_yanlis_parolada_kilitlenir(
    y2_kaydi, onceki_hata, beklenen_kod, beklenen_sayac
):
    y2_kaydi.ayarla(onceki_hata, None)
    kod = yanlis_giris_kodu("Y2")
    assert (kod, y2_kaydi.hatali_giris()) == (beklenen_kod, beklenen_sayac)


def test_kilit_suresi_15_dakikadir(y2_kaydi):
    y2_kaydi.ayarla(4, None)
    yanlis_giris("Y2")
    assert 890 < y2_kaydi.kalan_saniye() <= 900


def test_basarili_giris_hata_sayacini_sifirlar(y2_kaydi):
    y2_kaydi.ayarla(4, None)
    dogru_giris("Y2")
    assert y2_kaydi.hatali_giris() == 0


def test_kilitli_hesap_dogru_parolayla_da_acilmaz(y2_kaydi):
    y2_kaydi.ayarla(5, 15)
    yanit = dogru_giris("Y2")
    assert (yanit.status_code, yanit.json()["code"]) == (403, "ACCOUNT_LOCKED")


def test_kilitliyken_yanlis_parola_hesabin_kilitli_oldugunu_soylemez(y2_kaydi):
    y2_kaydi.ayarla(5, 15)
    assert yanlis_giris_kodu("Y2") == 401


def test_kilitliyken_yanlis_parola_sayaci_artirmaz(y2_kaydi):
    y2_kaydi.ayarla(5, 15)
    yanlis_giris("Y2")
    assert y2_kaydi.hatali_giris() == 5


def test_bir_hesabin_kilidi_digerini_etkilemez(y2_kaydi):
    y2_kaydi.ayarla(5, 15)
    assert dogru_giris("Y3").status_code == 200


def test_kilit_suresi_dolunca_giris_yapilir(y2_kaydi):
    y2_kaydi.ayarla(5, -1)
    assert dogru_giris("Y2").status_code == 200


def test_ayni_anda_bes_yanlis_giris_hesabi_kilitler(y2_kaydi):
    with ThreadPoolExecutor(max_workers=5) as havuz:
        kodlar = sorted(havuz.map(yanlis_giris_kodu, ["Y2"] * 5))
    assert kodlar == [401, 401, 401, 401, 403]
