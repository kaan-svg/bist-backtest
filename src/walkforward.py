"""Walk-forward: her yil, o yila kadarki veriyle en iyi parametreyi sec ve o yil uygula.

Tek bir egitim/test ayrimi tek bir test donemine baglidir; o donem sans eseri iyi veya
kotu olabilir. Walk-forward bunu her yil tekrarlar:
    2018-2020 ile sec -> 2021'de uygula
    2018-2021 ile sec -> 2022'de uygula
    ...
Uygulanan yillarin getirileri birlestirilince, "her yil gecmise bakarak en iyisini secen"
gercekci bir yatirimcinin sonucu cikar. Bu, gecmise bakarak secilmis tek bir parametrenin
tum donemdeki sonucundan (asiri uyumlu) farklidir.

Not: Yil basinda secilen parametre degisirse ve pozisyon farkliysa bir islem maliyeti
eklenir (eski stratejiden yenisine gecis).
"""
import math

import pandas as pd

from src.motor import VARSAYILAN_MALIYET, backtest
from src.olcutler import maksimum_dusus, sharpe, yillik_getiri
from src.strateji import AlTut
from src.tarama import dilim_olcutleri


def _puan(x):
    return -math.inf if x is None or (isinstance(x, float) and math.isnan(x)) else x


def walk_forward(df, stratejiler, test_yillari, endeks=None, olcut="sharpe", maliyet=VARSAYILAN_MALIYET):
    """Dondurur: {'yillar': DataFrame (yil, secilen, egitim, test olcutleri),
                  'getiri': birlesik test getirisi, 'ozet': {wf, al_tut, endeks} olcutleri}."""
    sonuclar = {str(s): backtest(df, s, maliyet=maliyet) for s in stratejiler}
    al_tut = backtest(df, AlTut(), maliyet=maliyet)
    endeks_r = backtest(endeks, AlTut(), maliyet=maliyet) if endeks is not None else None

    satirlar, parcalar = [], []
    onceki_ad = None
    for yil in test_yillari:
        bas, bit = f"{yil}-01-01", f"{yil}-12-31"
        egitim_bitis = df.index[df.index < bas]
        if len(egitim_bitis) < 250 or len(df.loc[bas:bit]) < 20:
            raise ValueError(f"{yil} icin yeterli veri yok (egitim {len(egitim_bitis)} gun)")
        egitim_bitis = egitim_bitis[-1]
        puanlar = {ad: _puan(dilim_olcutleri(r, None, egitim_bitis)[olcut]) for ad, r in sonuclar.items()}
        secilen = max(puanlar, key=puanlar.get)   # esitlikte ilk aday (sira sabit)
        r = sonuclar[secilen]
        g = r.getiri.loc[bas:bit].copy()
        if onceki_ad is not None and onceki_ad != secilen:
            eski_poz = sonuclar[onceki_ad].pozisyon.loc[:egitim_bitis].iloc[-1]
            yeni_poz = r.pozisyon.loc[:egitim_bitis].iloc[-1]
            if eski_poz != yeni_poz:   # gecis icin pozisyon degistirmek gerekir
                g.iloc[0] = (1 + g.iloc[0]) * (1 - maliyet.islem_basi) - 1
        parcalar.append(g)
        onceki_ad = secilen
        test = dilim_olcutleri(r, bas, bit)
        satir = {"yil": yil, "secilen": secilen, "egitim": puanlar[secilen], "test_sharpe": test["sharpe"],
                 "test_yillik": test["yillik_getiri"],
                 "al_tut_yillik": dilim_olcutleri(al_tut, bas, bit)["yillik_getiri"]}
        if endeks_r is not None:
            satir["endeks_yillik"] = dilim_olcutleri(endeks_r, bas, bit)["yillik_getiri"]
        satirlar.append(satir)

    getiri = pd.concat(parcalar).rename("getiri")
    bas, bit = getiri.index[0], getiri.index[-1]

    def olc(g):
        sermaye = pd.concat([pd.Series([1.0], index=[g.index[0] - pd.Timedelta(days=1)]), (1 + g).cumprod()])
        return {"yillik": yillik_getiri(sermaye), "sharpe": sharpe(g), "maks_dusus": maksimum_dusus(sermaye)["oran"]}

    ozet = {"walk_forward": olc(getiri), "al_tut": olc(al_tut.getiri.loc[bas:bit])}
    if endeks_r is not None:
        ozet["endeks"] = olc(endeks_r.getiri.loc[bas:bit])
    return {"yillar": pd.DataFrame(satirlar), "getiri": getiri, "ozet": ozet}


def metin(sonuc, ad):
    y = sonuc["yillar"]
    endeks_var = "endeks_yillik" in y.columns
    s = [f"{'Yil':<6}{'Secilen (gecmis veriyle)':<42}{'Strateji':>10}{'Al-tut':>9}" + (f"{'BIST100':>9}" if endeks_var else "")]
    for _, r in y.iterrows():
        s.append(f"{r['yil']:<6}{r['secilen'][:41]:<42}{r['test_yillik']:>+10.0%}{r['al_tut_yillik']:>+9.0%}"
                 + (f"{r['endeks_yillik']:>+9.0%}" if endeks_var else ""))
    o = sonuc["ozet"]
    s += ["", f"{'Birlesik ' + str(y['yil'].iloc[0]) + '-' + str(y['yil'].iloc[-1]):<20}{'Yillik':>9}{'Sharpe':>8}{'MaksDusus':>11}"]
    for etiket, anahtar in ((f"{ad} walk-forward", "walk_forward"), ("al-tut", "al_tut"), ("BIST 100 al-tut", "endeks")):
        if anahtar in o:
            v = o[anahtar]
            sh = "-" if v["sharpe"] is None else f"{v['sharpe']:.2f}"
            s.append(f"{etiket[:19]:<20}{v['yillik']:>+9.1%}{sh:>8}{v['maks_dusus']:>11.0%}")
    degisim = int((y["secilen"] != y["secilen"].shift()).sum() - 1)
    s.append(f"\nSecilen parametre {len(y)} yilda {degisim} kez degisti.")
    return "\n".join(s)
