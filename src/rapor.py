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


TEST_YILLARI = list(range(2021, 2026))


def _uygun_yillar(df, yillar=TEST_YILLARI, min_egitim=500):
    """Oncesinde en az min_egitim islem gunu ve icinde en az 20 gun olan yillar."""
    return [y for y in yillar if (df.index < f"{y}-01-01").sum() >= min_egitim
            and ((df.index >= f"{y}-01-01") & (df.index <= f"{y}-12-31")).sum() >= 20]


def walkforward_bolumu(df, endeks, ad):
    """Tek hisse icin: her strateji ailesinde yil yil secim ve birlesik sonuc."""
    from src.karsilastirma import hizala
    from src.walkforward import metin, walk_forward
    df, endeks = hizala(df, endeks)
    yillar = _uygun_yillar(df)
    if not yillar:
        return ["### Walk-forward", "", "Skipped: not enough data before the test years.", ""]
    s = [f"### Walk-forward: re-choose the parameters every year ({yillar[0]}-{yillar[-1]})", "",
         "Each year the best parameters are chosen with all data before that year, then used for that "
         "year only. This is what someone actually using the strategy could have done.", "", "```"]
    for sinif, p in IZGARALAR.items():
        s += [f"== {sinif.__name__} ==", metin(walk_forward(df, izgara(sinif, p), yillar, endeks=endeks), ad), ""]
    return s + ["```", ""]


def walkforward_evren(veriler, endeks):
    """20 hisse icin: walk-forward kac hissede al-tut'u ve endeksi gecti (birlesik test yillari)."""
    import statistics

    from src.karsilastirma import hizala
    from src.walkforward import walk_forward
    satirlar = []
    for sinif, p in IZGARALAR.items():
        adaylar = izgara(sinif, p)
        al_tut_gecti = endeks_gecti = n = 0
        wf_yillik, at_yillik = [], []
        for sembol, df in veriler.items():
            d, e = hizala(df, endeks)
            yillar = _uygun_yillar(d)
            if not yillar:
                continue
            o = walk_forward(d, adaylar, yillar, endeks=e)["ozet"]
            n += 1
            al_tut_gecti += o["walk_forward"]["yillik"] > o["al_tut"]["yillik"]
            endeks_gecti += o["walk_forward"]["yillik"] > o["endeks"]["yillik"]
            wf_yillik.append(o["walk_forward"]["yillik"])
            at_yillik.append(o["al_tut"]["yillik"])
        if n:
            satirlar.append(f"{sinif.__name__:<20}{n:>6}{al_tut_gecti:>10}{endeks_gecti:>10}"
                            f"{statistics.median(wf_yillik):>+13.1%}{statistics.median(at_yillik):>+13.1%}")
    if not satirlar:
        return []
    return ["### Walk-forward across stocks", "",
            "Same yearly re-selection on every stock; results over the combined test years.", "", "```",
            f"{'Aile':<20}{'Hisse':>6}{'>Al-tut':>10}{'>Endeks':>10}{'Med.WF yil.':>13}{'Med.al-tut':>13}",
            "-" * 72] + satirlar + ["```", ""]


def evren_bolumu(endeks, yukleyici, baslangic, bitis, n=20, grafik_klasoru=None):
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
    if grafik_klasoru is not None:
        from src.grafik import fark_grafigi
        kisa = {"hareketli_ortalama(kisa=20, uzun=50)": "Hareketli ort. 20/50",
                "hareketli_ortalama(kisa=50, uzun=200)": "Hareketli ort. 50/200",
                "momentum(pencere=126, esik=0.0)": "Momentum 6 ay", "rsi(periyot=14, alt=30, ust=70)": "RSI 14"}
        farklar = {kisa.get(ad, ad): list(g["al_tuta_gore"]) for ad, g in tablo.groupby("strateji", sort=False)
                   if ad != "al_tut"}
        gecen = sum(sum(v > 0 for v in x) for x in farklar.values())
        toplam = sum(len(x) for x in farklar.values())
        fark_grafigi(farklar, Path(grafik_klasoru) / "hisseler.png",
                     f"Stratejiler aynı hisseyi tutmayı {toplam} denemenin {gecen} tanesinde geçti",
                     f"Her nokta bir hisse ({len(secilen)} hisse, {baslangic[:4]}-{bitis[:4]}): stratejinin yıllık "
                     "getirisi eksi o hisseyi alıp tutmanın yıllık getirisi")
        s += ["![Strategies vs holding the same stock](hisseler.png)", ""]
    s += ["```", toplu_metin(toplu_ozet(tablo), endeks_yillik), "```", "",
          "`>Endeks`: number of stocks where the strategy's annual return beat BIST 100 buy-and-hold. "
          "`>Al-tut`: number where it beat simply holding that same stock.", ""]
    s += walkforward_evren({x: veriler[x] for x in secilen}, endeks)
    return s


def ilk_hisse_grafikleri(df, endeks, sembol, klasor):
    """Ilk hisse icin sermaye egrisi ve dusus grafigi."""
    from src.grafik import dusus_grafigi, sermaye_grafigi
    from src.karsilastirma import hizala
    from src.olcutler import dusus_serisi
    from src.strateji import AlTut, HareketliOrtalama, Momentum
    df, endeks = hizala(df, endeks)
    ad = sembol.replace(".IS", "")
    egriler = {}
    for etiket, veri, strateji in ((f"{ad} al-tut", df, AlTut()), ("BIST 100 al-tut", endeks, AlTut()),
                                   ("Hareketli ort. 50/200", df, HareketliOrtalama(50, 200)),
                                   ("Momentum 6 ay", df, Momentum())):
        r = backtest(veri, strateji)
        egriler[etiket] = r.sermaye / r.baslangic_sermaye
    sermaye_grafigi(egriler, Path(klasor) / "sermaye.png",
                    f"{ad}: 1 TL'nin büyümesi, stratejiler ve al-tut",
                    f"Logaritmik ölçek, maliyetler dahil, {df.index[0].year}-{df.index[-1].year}")
    dusus_grafigi({f"{ad} al-tut": dusus_serisi(egriler[f"{ad} al-tut"]),
                   "BIST 100 al-tut": dusus_serisi(egriler["BIST 100 al-tut"])},
                  Path(klasor) / "dusus.png", f"Zirveden düşüş: {ad} ve BIST 100 al-tut",
                  "Her gün, o güne kadarki en yüksek değerin ne kadar altında olunduğu")
    return ["![Equity curves](sermaye.png)", "", "![Drawdowns](dusus.png)", ""]


def rapor(semboller=SEMBOLLER, baslangic=BASLANGIC, bitis=BITIS, faiz=None, yukleyici=yukle, simdi=None,
          grafik_klasoru=None):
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
              f"{len(df)} trading days, {df.index[0].date()} - {df.index[-1].date()}.", ""]
        if grafik_klasoru is not None and sembol == semboller[0]:
            s += ilk_hisse_grafikleri(df, endeks, sembol, grafik_klasoru)
        s += ["```", tablo(ozetler), "", fark_tablosu(ozetler), "```", ""]
        if uyarilar:
            s += ["Data notes:", ""] + [f"- {u}" for u in uyarilar] + [""]
        s += tarama_bolumu(df, endeks)
        s += walkforward_bolumu(df, endeks, sembol.replace(".IS", ""))
    s += evren_bolumu(endeks, yukleyici, baslangic, bitis, grafik_klasoru=grafik_klasoru)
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
    if a.cikti:
        Path(a.cikti).parent.mkdir(parents=True, exist_ok=True)
    metin = rapor(a.semboller, faiz=a.faiz, grafik_klasoru=Path(a.cikti).parent if a.cikti else None)
    if a.cikti:
        Path(a.cikti).write_text(metin, encoding="utf-8")
        print(f"Yazildi: {a.cikti}")
    else:
        print(metin)
