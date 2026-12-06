import numpy as np
import pandas as pd

from src.grafik import dusus_grafigi, fark_grafigi, sermaye_grafigi


def egri(tohum, gun=500):
    r = np.random.default_rng(tohum)
    return pd.Series(np.exp(np.cumsum(r.normal(0.001, 0.02, gun))), index=pd.bdate_range("2018-01-01", periods=gun))


def png_mi(yol):
    return yol.exists() and yol.read_bytes()[:8] == b"\x89PNG\r\n\x1a\n" and yol.stat().st_size > 10_000


def test_sermaye_ve_dusus_grafigi(tmp_path):
    seriler = {"A al-tut": egri(1), "BIST 100": egri(2), "Strateji": egri(3)}
    sermaye_grafigi(seriler, tmp_path / "s.png", "baslik", "alt")
    dusus_grafigi({k: v / v.cummax() - 1 for k, v in list(seriler.items())[:2]}, tmp_path / "d.png", "b", "a")
    assert png_mi(tmp_path / "s.png") and png_mi(tmp_path / "d.png")


def test_fark_grafigi(tmp_path):
    fark_grafigi({"Strateji 1": [-0.1, 0.05, -0.2], "Strateji 2": [-0.3, -0.1, 0.0]}, tmp_path / "f.png", "b", "a")
    assert png_mi(tmp_path / "f.png")
