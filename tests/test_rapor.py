from datetime import datetime, timezone

import numpy as np
import pytest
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


@pytest.fixture(autouse=True)
def kucuk_aday_listesi(monkeypatch):
    import src.evren
    monkeypatch.setattr(src.evren, "adaylari_oku", lambda: ["AAA.IS", "BBB.IS", "THYAO.IS"])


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


def test_rapor_coklu_hisse_bolumu():
    def uzun(sembol, bas, bit):
        df, u = sahte_yukle(sembol, bas, bit)
        df.index = pd.bdate_range("2017-01-02", periods=len(df))
        df["hacim"] = float(len(sembol) + (sembol == "BBB.IS"))
        return df, u
    metin = rapor(["THYAO.IS"], yukleyici=uzun)
    assert "## 3 stocks" in metin and "survivorship" in metin and ">Endeks" in metin


def test_rapor_coklu_hisse_veri_yoksa_atlanir():
    assert "Skipped: no candidate has data before" in rapor(["THYAO.IS"], yukleyici=sahte_yukle)


def test_rapor_grafikleri(tmp_path):
    def uzun(sembol, bas, bit):
        df, u = sahte_yukle(sembol, bas, bit)
        df.index = pd.bdate_range("2017-01-02", periods=len(df))
        df["hacim"] = float(len(sembol))
        return df, u
    metin = rapor(["THYAO.IS"], yukleyici=uzun, grafik_klasoru=tmp_path)
    for ad in ("sermaye.png", "dusus.png", "hisseler.png"):
        assert (tmp_path / ad).exists() and f"]({ad})" in metin


def test_grafik_basliklari_veriden_gelir(tmp_path):
    """Basliklar sabit bir sonuc iddia etmemeli: gecen sayisi veriden hesaplanir."""
    import src.grafik
    basliklar = []
    gercek = src.grafik.fark_grafigi
    src.grafik.fark_grafigi = lambda farklar, yol, baslik, alt: basliklar.append((baslik, farklar))
    try:
        def uzun(sembol, bas, bit):
            df, u = sahte_yukle(sembol, bas, bit)
            df.index = pd.bdate_range("2017-01-02", periods=len(df))
            df["hacim"] = float(len(sembol))
            return df, u
        rapor(["THYAO.IS"], yukleyici=uzun, grafik_klasoru=tmp_path)
    finally:
        src.grafik.fark_grafigi = gercek
    baslik, farklar = basliklar[0]
    gecen = sum(sum(v > 0 for v in x) for x in farklar.values())
    assert f"denemenin {gecen} tanesinde" in baslik


def test_rapor_walkforward_bolumleri():
    def cok_uzun(sembol, bas, bit):
        r = np.random.default_rng(len(sembol))
        k = 100 * np.exp(np.cumsum(r.normal(0.0005, 0.02, 2250)))
        df = pd.DataFrame({"acilis": k, "yuksek": k, "dusuk": k, "kapanis": k, "hacim": float(len(sembol))},
                          index=pd.bdate_range("2017-01-02", periods=2250))
        return df, []
    metin = rapor(["THYAO.IS"], yukleyici=cok_uzun)
    assert "### Walk-forward: re-choose" in metin and "2021" in metin
    assert "### Walk-forward across stocks" in metin and ">Al-tut" in metin


def test_rapor_walkforward_kisa_veride_atlanir():
    def kisa(sembol, bas, bit):
        df, u = sahte_yukle(sembol, bas, bit)
        return df.iloc[:400], u   # 2020 basi - 2021 ortasi: hicbir test yilindan once 500 gun yok
    assert "Skipped: not enough data before the test years" in rapor(["THYAO.IS"], yukleyici=kisa)
