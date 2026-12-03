"""Gercek veriyle backtest raporu uretir (markdown).

GitHub Actions'ta elle tetiklenir (.github/workflows/rapor.yml): veriyi indirir,
tum stratejileri calistirir ve sonucu rapor/SONUCLAR.md olarak repoya kaydeder.
Boylece sonuclar her seferinde ayni kodla, herkesin gorebilecegi sekilde uretilir.

Yerelde:
    python -m src.rapor                       # ekrana yazar
    python -m src.rapor --cikti rapor/SONUCLAR.md --faiz 0.30
"""
import argparse
from datetime import datetime, timezone
from pathlib import Path

from src.karsilastirma import ENDEKS, fark_tablosu, karsilastir, olcek_duzelt
from src.olcutler import tablo
from src.tarama import IZGARALAR, dilim_olcutleri, egitim_test, izgara, ozet_metni
from src.motor import backtest
from src.strateji import RSI, AlTut, HareketliOrtalama, Momentum
from src.veri import yukle

SEMBOLLER = ["THYAO.IS"]
BASLANGIC, BITIS = "2018-01-01", "2025-12-31"
BOLME = "2023-01-01"   # egitim: oncesi, test: sonrasi


def stratejiler():
    return [AlTut(), HareketliOrtalama(20, 50), HareketliOrtalama(50, 200), RSI(), Momentum()]


def tarama_bolumu(df, endeks, bolme=BOLME):
    """Her strateji ailesi icin: egitimde en iyi parametre testte ne yapti?"""
    from src.karsilastirma import hizala
    from src.strateji import AlTut
    df, endeks = hizala(df, endeks)
    once, sonra = (df.index < bolme).sum(), (df.index >= bolme).sum()
    if once < 250 or sonra < 120:
        return [f"### Parameter search", "", f"Skipped: not enough data around {bolme} "
                f"({once} train days, {sonra} test days; need 250 and 120).", ""]
    bitis = df.index[df.index < bolme][-1].date()
    s = [f"### Parameter search: train {df.index[0].date()} - {bitis}, test {bolme} - {df.index[-1].date()}", "",
         "The best parameters are chosen on the train period only, then measured on the test period.", "",
         "```"]
    for ad, veri in (("al_tut", df), ("BIST 100 al-tut", endeks)):
        r = backtest(veri, AlTut())
        e, t = dilim_olcutleri(r, None, str(bitis)), dilim_olcutleri(r, bolme, None)
        s.append(f"Referans {ad:<16} Sharpe egitim {e['sharpe']:.2f}, test {t['sharpe']:.2f}")
    for sinif, p in IZGARALAR.items():
        s += ["", f"== {sinif.__name__} ==", ozet_metni(egitim_test(df, izgara(sinif, p), bolme))]
    return s + ["```", ""]


def evren_bolumu(endeks, yukleyici, baslangic, bitis, n=20):
    """Aday listesinden 2017 likiditesine gore secilen hisselerde tum stratejiler."""
    from src.evren import adaylari_oku, coklu_backtest, likidite_sec, toplu_metin, toplu_ozet
    veriler, eksik = {}, []
    for sembol in adaylari_oku():
        try:
            veriler[sembol] = yukleyici(sembol, "2017-01-01", bitis)[0]
        except ValueError:
            eksik.append(sembol)
    secilen, _ = likidite_sec(veriler, baslangic, n)
    if not secilen:
        return ["## Multiple stocks", "", f"Skipped: no candidate has data before {baslangic} "
                "to choose by liquidity.", ""]
    tablo, endeks_yillik = coklu_backtest({s: veriler[s] for s in secilen}, endeks, stratejiler(), baslangic)
    s = [f"## {len(secilen)} stocks", "",
         f"Chosen by a rule fixed before looking at returns: the {n} most liquid names from "
         "`data/adaylar.csv` by average daily traded value in 2017. Known bias: every candidate still "
         "trades today (survivorship).", "",
         "Stocks: " + ", ".join(x.replace(".IS", "") for x in secilen), ""]
    if eksik:
        s += ["No data: " + ", ".join(eksik), ""]
    s += ["```", toplu_metin(toplu_ozet(tablo), endeks_yillik), "```", "",
          "`>Endeks`: number of stocks where the strategy's annual return beat BIST 100 buy-and-hold. "
          "`>Al-tut`: number where it beat simply holding that same stock.", ""]
    return s


def rapor(semboller=SEMBOLLER, baslangic=BASLANGIC, bitis=BITIS, faiz=None, yukleyici=yukle, simdi=None):
    simdi = simdi or datetime.now(timezone.utc)
    endeks, endeks_uyari = yukleyici(ENDEKS, baslangic, bitis)
    endeks, olcek_uyari = olcek_duzelt(endeks)
    s = ["# Backtest results", "",
         f"Generated {simdi:%Y-%m-%d %H:%M} UTC by `python -m src.rapor`. "
         f"Period {baslangic} - {bitis}. Costs included "
         "(commission 0.15% + BSMV + slippage 0.05% per trade).",
         "Benchmark: BIST 100 buy-and-hold" + (f", deposit rate {faiz:.0%}/year." if faiz is not None
                                              else "; no deposit rate given."),
         "", "> For research only, not investment advice.", ""]
    for sembol in semboller:
        df, uyarilar = yukleyici(sembol, baslangic, bitis)
        ozetler, _ = karsilastir(df, endeks, stratejiler(), faiz=faiz)
        s += [f"## {sembol}", "",
              f"{len(df)} trading days, {df.index[0].date()} - {df.index[-1].date()}.", "",
              "```", tablo(ozetler), "", fark_tablosu(ozetler), "```", ""]
        if uyarilar:
            s += ["Data notes:", ""] + [f"- {u}" for u in uyarilar] + [""]
        s += tarama_bolumu(df, endeks)
    s += evren_bolumu(endeks, yukleyici, baslangic, bitis)
    notlar = endeks_uyari + olcek_uyari
    if notlar:
        s += [f"## {ENDEKS} data notes", ""] + [f"- {u}" for u in notlar] + [""]
    return "\n".join(s)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--semboller", nargs="*", default=SEMBOLLER)
    ap.add_argument("--faiz", type=float, default=None)
    ap.add_argument("--cikti", help="markdown dosyasi; verilmezse ekrana yazar")
    a = ap.parse_args()
    metin = rapor(a.semboller, faiz=a.faiz)
    if a.cikti:
        Path(a.cikti).parent.mkdir(parents=True, exist_ok=True)
        Path(a.cikti).write_text(metin, encoding="utf-8")
        print(f"Yazildi: {a.cikti}")
    else:
        print(metin)
