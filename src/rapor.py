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
from src.strateji import RSI, AlTut, HareketliOrtalama, Momentum
from src.veri import yukle

SEMBOLLER = ["THYAO.IS"]
BASLANGIC, BITIS = "2018-01-01", "2025-12-31"


def stratejiler():
    return [AlTut(), HareketliOrtalama(20, 50), HareketliOrtalama(50, 200), RSI(), Momentum()]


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
