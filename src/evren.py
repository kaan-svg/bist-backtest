"""Birden fazla hissede backtest: tek hisse sonucunun sans olup olmadigini olcer.

Hisse secimi, sonradan bilinen getirilere bakmadan yapilmali. Kural:
  1. data/adaylar.csv: 2018'de buyuk ve likit olan hisselerden bir aday listesi.
  2. Bu listeden, 2017 yilindaki ortalama gunluk islem tutarina (fiyat x hacim) gore
     en likit N hisse secilir. Secim sadece 2017 verisini kullanir.

Bilinen zayiflik (hayatta kalanlar yanliligi): aday listesindeki hisselerin hepsi bugun
hala islem goruyor. 2018-2025 arasinda batan veya borsadan cikan sirketler listede
olmadigi icin sonuclar biraz iyimser olabilir.
"""
import csv
from pathlib import Path

import pandas as pd

from src.karsilastirma import beta_korelasyon
from src.motor import backtest
from src.olcutler import ozet
from src.strateji import AlTut

ADAY_DOSYASI = Path(__file__).resolve().parent.parent / "data" / "adaylar.csv"


def adaylari_oku(yol=ADAY_DOSYASI):
    with open(yol, newline="", encoding="utf-8") as f:
        return [r["sembol"].strip() for r in csv.DictReader(f) if r["sembol"].strip()]


def likidite_sec(veriler, secim_bitis, n):
    """{sembol: df} icinden, secim_bitis'ten ONCEKI verideki ortalama gunluk islem tutarina
    gore en likit n sembol. (secilenler, {sembol: tutar}) dondurur. Secim tarihinden onceki
    verisi olmayan sembol secilemez."""
    tutar = {}
    for sembol, df in veriler.items():
        once = df.loc[df.index < pd.Timestamp(secim_bitis)]
        if len(once) >= 20:
            tutar[sembol] = float((once["kapanis"] * once["hacim"]).mean())
    sirali = sorted(tutar, key=tutar.get, reverse=True)
    return sirali[:n], tutar


def coklu_backtest(veriler, endeks, stratejiler, baslangic, **backtest_kw):
    """Her hisse ve strateji icin ozet satiri (DataFrame).

    Sinyaller hissenin tum verisiyle (2017'den) hesaplanir, olcutler baslangic tarihinden
    itibaren olculur; boylece 200 gunluk ortalama gibi gostergeler donem basinda hazirdir.
    """
    from src.tarama import dilim_olcutleri

    endeks_r = backtest(endeks, AlTut(), **backtest_kw)
    endeks_yillik = dilim_olcutleri(endeks_r, baslangic, None)["yillik_getiri"]
    endeks_getiri = endeks_r.getiri.loc[baslangic:]
    satirlar = []
    for sembol, df in veriler.items():
        hisse = []
        for s in stratejiler:
            r = backtest(df, s, **backtest_kw)
            d = dilim_olcutleri(r, baslangic, None)
            beta, _ = beta_korelasyon(r.getiri.loc[baslangic:], endeks_getiri)
            hisse.append({"sembol": sembol, "strateji": str(s), "yillik": d["yillik_getiri"],
                          "sharpe": d["sharpe"], "maks_dusus": d["maksimum_dusus"], "islem": d["islem"],
                          "beta": beta, "endekse_gore": d["yillik_getiri"] - endeks_yillik})
        al_tut = next((h["yillik"] for h in hisse if h["strateji"] == "al_tut"), None)
        for h in hisse:
            h["al_tuta_gore"] = None if al_tut is None else h["yillik"] - al_tut
        satirlar += hisse
    return pd.DataFrame(satirlar), endeks_yillik


def toplu_ozet(tablo):
    """Strateji basina: kac hissede endeksi / kendi al-tut'unu gecti, medyan degerler."""
    g = tablo.groupby("strateji", sort=False)
    return pd.DataFrame({
        "hisse": g.size(),
        "endeksi_gecti": g["endekse_gore"].apply(lambda x: int((x > 0).sum())),
        "al_tutu_gecti": g["al_tuta_gore"].apply(lambda x: int((x > 0).sum())),
        "medyan_yillik": g["yillik"].median(),
        "medyan_sharpe": g["sharpe"].median(),
        "medyan_maks_dusus": g["maks_dusus"].median(),
    })


def toplu_metin(toplu, endeks_yillik):
    s = [f"BIST 100 al-tut yillik: {endeks_yillik:+.1%}", "",
         f"{'Strateji':<40}{'Hisse':>6}{'>Endeks':>9}{'>Al-tut':>9}{'Med.yillik':>11}{'Med.Sharpe':>11}"
         f"{'Med.dusus':>10}", "-" * 96]
    for ad, r in toplu.iterrows():
        sh = "-" if pd.isna(r["medyan_sharpe"]) else f"{r['medyan_sharpe']:.2f}"
        al = "-" if ad == "al_tut" else f"{int(r['al_tutu_gecti'])}"
        s.append(f"{ad[:39]:<40}{int(r['hisse']):>6}{int(r['endeksi_gecti']):>9}{al:>9}"
                 f"{r['medyan_yillik']:>+11.1%}{sh:>11}{r['medyan_maks_dusus']:>10.0%}")
    return "\n".join(s)
