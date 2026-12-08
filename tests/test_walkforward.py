import numpy as np
import pandas as pd
import pytest

from src.motor import MALIYETSIZ, backtest
from src.strateji import AlTut, HareketliOrtalama, Strateji
from src.tarama import IZGARALAR, izgara
from src.walkforward import metin, walk_forward


def rastgele_veri(gun=1500, tohum=0):
    r = np.random.default_rng(tohum)
    k = 100 * np.exp(np.cumsum(r.normal(0.0004, 0.02, gun)))
    return pd.DataFrame({"acilis": k * np.exp(r.normal(0, 0.01, gun)), "kapanis": k},
                        index=pd.bdate_range("2018-01-01", periods=gun))


ADAYLAR = izgara(HareketliOrtalama, IZGARALAR[HareketliOrtalama])


def test_yapi():
    s = walk_forward(rastgele_veri(), ADAYLAR, [2020, 2021, 2022], endeks=rastgele_veri(tohum=5))
    assert list(s["yillar"]["yil"]) == [2020, 2021, 2022]
    assert s["getiri"].index[0].year == 2020 and s["getiri"].index[-1].year == 2022
    assert set(s["ozet"]) == {"walk_forward", "al_tut", "endeks"}
    assert "walk-forward" in metin(s, "MA")


def test_her_yilin_secimi_o_yila_bakmaz():
    """2021 secimi, 2021 ve sonrasinin fiyatlari ne olursa olsun ayni kalmali."""
    df = rastgele_veri()
    once = walk_forward(df, ADAYLAR, [2021])["yillar"]["secilen"].iloc[0]
    for faktor in (0.3, 3.0):
        bozuk = df.copy()
        maske = bozuk.index >= "2021-01-01"
        bozuk.loc[maske] *= np.linspace(1, faktor, maske.sum())[:, None]
        assert walk_forward(bozuk, ADAYLAR, [2021])["yillar"]["secilen"].iloc[0] == once


def test_tek_aday_al_tut_ile_ayni():
    """Tek aday al-tut ise walk-forward sonucu al-tut'un ayni donemdeki sonucu olmali."""
    df = rastgele_veri()
    s = walk_forward(df, [AlTut()], [2020, 2021], maliyet=MALIYETSIZ)
    assert s["ozet"]["walk_forward"]["yillik"] == pytest.approx(s["ozet"]["al_tut"]["yillik"])


def test_gecis_maliyeti():
    """2018-2019 yukselis, 2020 sert dusus. 2020 icin 'hep hissede' secilir, 2021 icin (2018-2020
    zararda oldugu icin) 'hep nakitte' secilir. Gecis pozisyon degistirdigi icin 2021'in ilk gunu
    tam bir islem maliyeti kesilmeli; nakitte baska getiri olmadigi icin o gunun getirisi -maliyet."""
    from src.motor import VARSAYILAN_MALIYET

    class Sabit(Strateji):
        def __init__(self, deger):
            super().__init__("sabit", "test", {"deger": deger})

        def sinyal(self, df):
            return pd.Series(self.parametreler["deger"], index=df.index, dtype="int8")

    tarih = pd.bdate_range("2018-01-01", "2021-12-31")
    yukselis, dusus, duz = tarih < "2020-01-01", tarih.year == 2020, tarih.year == 2021
    k = np.empty(len(tarih))
    k[yukselis] = np.linspace(100, 200, yukselis.sum())
    k[dusus] = np.linspace(200, 40, dusus.sum())       # 2018 basina gore 2020 sonu: 0.4x
    k[duz] = 40.0
    df = pd.DataFrame({"acilis": k, "kapanis": k}, index=tarih)
    s = walk_forward(df, [Sabit(1), Sabit(0)], [2020, 2021], olcut="yillik_getiri")
    assert list(s["yillar"]["secilen"]) == ["sabit(deger=1)", "sabit(deger=0)"]
    assert s["getiri"].loc["2021"].iloc[0] == pytest.approx(-VARSAYILAN_MALIYET.islem_basi)
    assert (s["getiri"].loc["2021"].iloc[1:] == 0).all()


def test_yetersiz_veri():
    with pytest.raises(ValueError, match="yeterli veri"):
        walk_forward(rastgele_veri(gun=300), ADAYLAR, [2018])


def test_rastgele_veride_walk_forward_al_tutu_genelde_gecemez():
    """Desen olmayan veride yillik yeniden secim, al-tut'u sistematik olarak gecmemeli."""
    farklar = []
    for t in range(6):
        s = walk_forward(rastgele_veri(tohum=t), ADAYLAR, [2021, 2022, 2023])
        farklar.append(s["ozet"]["walk_forward"]["yillik"] - s["ozet"]["al_tut"]["yillik"])
    assert np.mean(farklar) < 0.05
