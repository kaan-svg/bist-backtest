import numpy as np
import pandas as pd
import pytest

from src.evren import adaylari_oku, coklu_backtest, likidite_sec, toplu_metin, toplu_ozet
from src.strateji import AlTut, HareketliOrtalama


def veri(tohum, hacim=1000.0, gun=600, kayma=0.0005, baslangic="2017-01-02"):
    r = np.random.default_rng(tohum)
    k = 100 * np.exp(np.cumsum(r.normal(kayma, 0.02, gun)))
    return pd.DataFrame({"acilis": k * np.exp(r.normal(0, 0.005, gun)), "kapanis": k, "hacim": hacim},
                        index=pd.bdate_range(baslangic, periods=gun))


def test_adaylar_dosyasi():
    adaylar = adaylari_oku()
    assert len(adaylar) >= 20 and all(a.endswith(".IS") for a in adaylar)
    assert len(set(adaylar)) == len(adaylar)


def test_likidite_secimi_sadece_gecmise_bakar():
    v = {"A": veri(1, hacim=10.0), "B": veri(2, hacim=1000.0), "C": veri(3, hacim=100.0)}
    secilen, _ = likidite_sec(v, "2018-01-01", 2)
    assert secilen == ["B", "C"]
    # 2018 sonrasinda A'nin hacmi patlasa bile secim degismemeli
    v["A"].loc["2018-01-01":, "hacim"] = 1e9
    assert likidite_sec(v, "2018-01-01", 2)[0] == ["B", "C"]


def test_likidite_secimi_gec_baslayan_hisseyi_almaz():
    v = {"Eski": veri(1), "Yeni": veri(2, hacim=1e9, baslangic="2018-06-01")}
    assert likidite_sec(v, "2018-01-01", 2)[0] == ["Eski"]


def test_coklu_backtest_ve_ozet():
    v = {"A": veri(1), "B": veri(2), "C": veri(3)}
    tablo, endeks_yillik = coklu_backtest(v, veri(9), [AlTut(), HareketliOrtalama(10, 50)], "2018-01-01")
    assert len(tablo) == 6
    assert (tablo.loc[tablo["strateji"] == "al_tut", "al_tuta_gore"] == 0).all()
    t = toplu_ozet(tablo)
    assert list(t.index) == ["al_tut", "hareketli_ortalama(kisa=10, uzun=50)"]
    assert (t["hisse"] == 3).all() and t.loc["al_tut", "al_tutu_gecti"] == 0
    assert "BIST 100" in toplu_metin(t, endeks_yillik)


def test_endekse_gore_ayni_seri():
    """Hisse ile endeks ayniysa al-tut'un endekse gore farki 0 olmali."""
    e = veri(5)
    tablo, _ = coklu_backtest({"E": e.copy()}, e, [AlTut()], "2018-01-01")
    assert tablo["endekse_gore"].iloc[0] == pytest.approx(0, abs=1e-12)
