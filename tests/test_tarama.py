import numpy as np
import pandas as pd
import pytest

from src.motor import MALIYETSIZ, backtest
from src.olcutler import ozet
from src.strateji import AlTut, HareketliOrtalama, Momentum
from src.tarama import IZGARALAR, dilim_olcutleri, egitim_test, izgara, ozet_metni, spearman_korelasyon, tara


def rastgele_veri(gun=800, tohum=0):
    r = np.random.default_rng(tohum)
    k = 100 * np.exp(np.cumsum(r.normal(0.0004, 0.02, gun)))
    return pd.DataFrame({"acilis": k * np.exp(r.normal(0, 0.01, gun)), "kapanis": k},
                        index=pd.bdate_range("2018-01-01", periods=gun))


def test_izgara_gecersizleri_atlar():
    s = izgara(HareketliOrtalama, {"kisa": [10, 50], "uzun": [20, 50]})
    assert [str(x) for x in s] == ["hareketli_ortalama(kisa=10, uzun=20)", "hareketli_ortalama(kisa=10, uzun=50)"]


def test_varsayilan_izgaralar():
    sayilar = {k.__name__: len(izgara(k, v)) for k, v in IZGARALAR.items()}
    assert sayilar == {"HareketliOrtalama": 21, "RSI": 48, "Momentum": 12}   # MA: 5+5+4+4+3


def test_dilim_tum_donemde_ozet_ile_ayni():
    df = rastgele_veri()
    r = backtest(df, HareketliOrtalama(10, 30))
    d, o = dilim_olcutleri(r), ozet(r)
    assert d["sharpe"] == pytest.approx(o["sharpe"])
    assert d["maksimum_dusus"] == pytest.approx(o["maksimum_dusus"])
    assert d["piyasada"] == pytest.approx(o["piyasada"])


def test_dilim_carpimi_tum_doneme_esit():
    """Iki dilimin toplam getirilerinin carpimi tum donemin getirisine esit olmali."""
    df = rastgele_veri()
    r = backtest(df, Momentum(60), maliyet=MALIYETSIZ)
    bol = df.index[400]
    once = (1 + r.getiri.loc[:df.index[399]]).prod()
    sonra = (1 + r.getiri.loc[bol:]).prod()
    assert once * sonra == pytest.approx(r.sermaye.iloc[-1] / r.baslangic_sermaye)


def test_tara():
    t = tara(rastgele_veri(), [AlTut(), HareketliOrtalama(10, 30)], "2019-01-01", "2019-12-31")
    assert list(t["strateji"]) == ["al_tut", "hareketli_ortalama(kisa=10, uzun=30)"]
    assert {"yillik_getiri", "sharpe", "maksimum_dusus"} <= set(t.columns)


def test_egitim_test_yapisi():
    df = rastgele_veri()
    s = egitim_test(df, izgara(HareketliOrtalama, IZGARALAR[HareketliOrtalama]), "2020-06-01")
    t = s["tablo"]
    assert s["aday"] == 21 and t["egitim_sirasi"].iloc[0] == 1
    assert s["secilen"] == t["strateji"].iloc[0]
    assert 1 <= s["secilenin_test_sirasi"] <= 21
    assert s["spearman"] is None or -1 <= s["spearman"] <= 1
    assert "Spearman" in ozet_metni(s)


def test_secim_test_verisine_bakmaz():
    """En onemli test: test donemindeki fiyatlar ne olursa olsun secilen parametre ayni kalmali.
    Secim test verisini kullansaydi bu, egitim/test ayrimini anlamsiz kilardi."""
    df = rastgele_veri()
    adaylar = izgara(HareketliOrtalama, IZGARALAR[HareketliOrtalama])
    bolme = "2020-06-01"
    secilen = egitim_test(df, adaylar, bolme)["secilen"]
    for faktor in (0.3, 3.0):
        bozuk = df.copy()
        bozuk.loc[bozuk.index >= bolme] *= np.linspace(1, faktor, (bozuk.index >= bolme).sum())[:, None]
        assert egitim_test(bozuk, adaylar, bolme)["secilen"] == secilen


def test_rastgele_veride_egitim_testi_ongormez():
    """Rastgele yuruyuste gercek bir desen yoktur: egitimde en iyi olan testte de en iyi olmamali
    (cok sayida tohum ortalamasinda siralama uyumu sifira yakin)."""
    adaylar = izgara(HareketliOrtalama, IZGARALAR[HareketliOrtalama])
    uyumlar = [egitim_test(rastgele_veri(tohum=t), adaylar, "2020-06-01")["spearman"] for t in range(8)]
    uyumlar = [u for u in uyumlar if u is not None]
    assert abs(np.mean(uyumlar)) < 0.35


def test_gecersiz_olcut():
    with pytest.raises(ValueError, match="olcut"):
        egitim_test(rastgele_veri(), [AlTut()], "2020-06-01", olcut="kar")


def test_spearman_elle():
    a = pd.Series([1.0, 2.0, 3.0, 4.0])
    assert spearman_korelasyon(a, a * 10) == pytest.approx(1.0)        # ayni siralama
    assert spearman_korelasyon(a, -a) == pytest.approx(-1.0)           # ters siralama
    assert spearman_korelasyon(a, pd.Series([1.0, 100.0, 2.0, 3.0])) == pytest.approx(0.4)
    assert spearman_korelasyon(a, pd.Series([5.0] * 4)) is None        # sabit seri


def test_testte_islem_yapmayan_aday_gosterimi():
    """Gercek THYAO raporunda gorulen durum: egitimin en iyisi testte hic islem acmiyor."""
    from src.strateji import Strateji

    class SadeceEgitimde(Strateji):
        def __init__(self, gun):
            super().__init__("egitimde", "test", {"gun": gun})

        def sinyal(self, df):
            s = pd.Series(0, index=df.index, dtype="int8")
            s.iloc[10:self.parametreler["gun"]] = 1
            return s

    df = rastgele_veri()
    sonuc = egitim_test(df, [SadeceEgitimde(300), HareketliOrtalama(10, 30), HareketliOrtalama(20, 50)],
                        "2020-06-01")
    metin = ozet_metni(sonuc)
    if sonuc["secilen"] == "egitimde(gun=300)":
        assert "HIC ISLEM YAPMADI" in metin
    assert "islem yok" in metin and "Testte hic islem yapmayan aday: 1/3" in metin
