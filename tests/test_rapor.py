from datetime import datetime, timezone

import numpy as np
import pandas as pd

from src.rapor import rapor


def sahte_yukle(sembol, bas, bit):
    r = np.random.default_rng(len(sembol))
    k = 100 * np.exp(np.cumsum(r.normal(0.0005, 0.02, 1000)))
    if sembol == "XU100.IS":
        k[:500] *= 100   # 2020'deki iki sifir atma gibi
    df = pd.DataFrame({"acilis": k, "yuksek": k, "dusuk": k, "kapanis": k, "hacim": 1.0},
                      index=pd.bdate_range("2020-01-01", periods=1000))
    return df, ["3 tatil dolgusu gun silindi"]


def test_rapor_icerigi():
    metin = rapor(["THYAO.IS"], yukleyici=sahte_yukle, simdi=datetime(2026, 11, 29, tzinfo=timezone.utc))
    assert metin.startswith("# Backtest results")
    assert "## THYAO.IS" in metin and "2026-11-29" in metin
    for ad in ("al_tut", "hareketli_ortalama", "rsi", "momentum", "BIST 100 al-tut"):
        assert ad in metin
    assert "olcek degisimi" in metin          # endeks olcek duzeltmesi raporlandi
    assert "tatil dolgusu" in metin           # veri notlari raporlandi
    assert "no deposit rate" in metin


def test_rapor_faiz_ile():
    metin = rapor(["THYAO.IS"], faiz=0.3, yukleyici=sahte_yukle)
    assert "deposit rate 30%" in metin and "Faize gore" in metin


def test_rapor_tarama_bolumu():
    metin = rapor(["THYAO.IS"], yukleyici=sahte_yukle)
    assert "Parameter search" in metin and "Spearman" in metin
    for ad in ("HareketliOrtalama", "RSI", "Momentum", "Referans al_tut"):
        assert ad in metin


def test_rapor_kisa_veride_tarama_atlanir():
    def kisa(sembol, bas, bit):
        df, u = sahte_yukle(sembol, bas, bit)
        return df.iloc[:600], u
    assert "Skipped: not enough data" in rapor(["THYAO.IS"], yukleyici=kisa)
