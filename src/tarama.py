"""Parametre taramasi ve egitim/test ayrimi (asiri uyum kontrolu).

Bir stratejinin parametrelerini (or. 20/50 yerine 10/30) gecmis veride deneyip en
iyisini secmek kolaydir; yeterince kombinasyon denendiginde biri mutlaka iyi cikar.
Soru, secilen parametrenin SECILIRKEN GORMEDIGI bir donemde de iyi olup olmadigidir.

Yontem:
  1. Egitim donemi (or. 2018-2022): tum parametreleri dene, olcute gore en iyisini sec.
  2. Test donemi (or. 2023-2025): secilen parametrenin sonucuna bak. Secim test
     verisine hic bakmadan yapilir.
  3. Butun parametrelerin egitim ve test siralamalarini karsilastir (Spearman). Siralama
     korunuyorsa egitimde iyi olan testte de iyidir; korunmuyorsa secim sansa dayalidir.

Sinyaller tum veri uzerinde hesaplanir, olcutler donem dilimlerinde olculur. Boylece
200 gunluk ortalama gibi uzun pencereler test donemine "isinmadan" girer; bu bir
lookahead degildir, cunku sinyaller zaten sadece gecmise bakar (testlerle kanitli).
"""
import itertools
import math

import pandas as pd

from src.motor import backtest
from src.olcutler import maksimum_dusus, sharpe, yillik_getiri
from src.strateji import RSI, HareketliOrtalama, Momentum

IZGARALAR = {
    HareketliOrtalama: {"kisa": [5, 10, 20, 30, 50], "uzun": [20, 50, 100, 150, 200]},
    RSI: {"periyot": [7, 14, 21], "alt": [20, 25, 30, 35], "ust": [65, 70, 75, 80]},
    Momentum: {"pencere": [20, 60, 126, 252], "esik": [0.0, 0.05, 0.1]},
}
OLCUTLER = ("sharpe", "yillik_getiri")


def izgara(sinif, parametreler):
    """Tum kombinasyonlardan gecerli olan stratejiler (or. kisa >= uzun atlanir)."""
    adlar = list(parametreler)
    stratejiler = []
    for degerler in itertools.product(*(parametreler[a] for a in adlar)):
        try:
            stratejiler.append(sinif(**dict(zip(adlar, degerler))))
        except ValueError:
            continue
    return stratejiler


def dilim_olcutleri(sonuc, baslangic=None, bitis=None):
    """Backtest sonucunun bir donem dilimindeki olcutleri. Sermaye dilimin basinda 1 kabul edilir."""
    g = sonuc.getiri.loc[baslangic:bitis]
    if len(g) < 2:
        raise ValueError(f"Dilimde yeterli gun yok: {baslangic} - {bitis}")
    sermaye = (1 + g).cumprod()
    sermaye = pd.concat([pd.Series([1.0], index=[g.index[0] - pd.Timedelta(days=1)]), sermaye])
    poz = sonuc.pozisyon.loc[baslangic:bitis]
    return {"yillik_getiri": yillik_getiri(sermaye), "sharpe": sharpe(g),
            "maksimum_dusus": maksimum_dusus(sermaye)["oran"], "piyasada": float(poz.mean()),
            "islem": int(poz.diff().abs().sum())}


def tara(df, stratejiler, baslangic=None, bitis=None, **backtest_kw):
    """Her strateji icin [baslangic, bitis] dilimindeki olcutler (DataFrame)."""
    satirlar = []
    for s in stratejiler:
        o = dilim_olcutleri(backtest(df, s, **backtest_kw), baslangic, bitis)
        satirlar.append({"strateji": str(s), **o})
    return pd.DataFrame(satirlar)


def spearman_korelasyon(a, b):
    """Siralamalar arasindaki Pearson korelasyonu. pandas'in method="spearman" secenegi
    scipy gerektiriyor; bu tanim ayni sonucu scipy olmadan verir (esitlikte ortalama sira)."""
    ra, rb = a.rank(), b.rank()
    if ra.std() == 0 or rb.std() == 0:
        return None
    return float(ra.corr(rb))


def _puan(deger):
    return -math.inf if deger is None or (isinstance(deger, float) and math.isnan(deger)) else deger


def egitim_test(df, stratejiler, bolme, olcut="sharpe", **backtest_kw):
    """bolme tarihinden onceki donemde en iyi stratejiyi secer, sonraki donemde olcer.

    Dondurur: {'tablo': her stratejinin egitim ve test olcutleri, 'secilen': str,
               'spearman': egitim ve test siralamalari arasindaki uyum (-1..1),
               'secilenin_test_sirasi': secilenin testteki sirasi (1 = en iyi), 'aday': n}
    """
    if olcut not in OLCUTLER:
        raise ValueError(f"olcut {OLCUTLER} olmali, verilen: {olcut}")
    bolme = pd.Timestamp(bolme)
    egitim_bitis = df.index[df.index < bolme][-1]
    satirlar = []
    for s in stratejiler:
        r = backtest(df, s, **backtest_kw)
        e = dilim_olcutleri(r, None, egitim_bitis)
        t = dilim_olcutleri(r, bolme, None)
        satirlar.append({"strateji": str(s), **{f"egitim_{k}": v for k, v in e.items()},
                         **{f"test_{k}": v for k, v in t.items()}})
    tablo = pd.DataFrame(satirlar)
    e_puan = tablo[f"egitim_{olcut}"].map(_puan)
    t_puan = tablo[f"test_{olcut}"].map(_puan)
    tablo["egitim_sirasi"] = e_puan.rank(ascending=False, method="min").astype(int)
    tablo["test_sirasi"] = t_puan.rank(ascending=False, method="min").astype(int)
    tablo = tablo.sort_values("egitim_sirasi").reset_index(drop=True)
    secilen = tablo.iloc[0]
    sonlu = e_puan.replace(-math.inf, float("nan")).notna() & t_puan.replace(-math.inf, float("nan")).notna()
    spearman = spearman_korelasyon(e_puan[sonlu], t_puan[sonlu]) if sonlu.sum() > 2 else None
    return {"tablo": tablo, "secilen": secilen["strateji"], "spearman": spearman,
            "secilenin_test_sirasi": int(secilen["test_sirasi"]), "aday": len(tablo), "olcut": olcut}


def ozet_metni(sonuc, ilk=5):
    """egitim_test sonucunu okunur metne cevirir. Test doneminde hic islem yapmayan
    adaylar sira yerine "islem yok" olarak gosterilir: olcutleri hesaplanamaz, sona
    yigilmalari "kotu sonuc" gibi okunmamali."""
    t = sonuc["tablo"]
    o = sonuc["olcut"]

    def f(x):
        return "-" if x is None or (isinstance(x, float) and math.isnan(x)) else (
            f"{x:+.0%}" if o == "yillik_getiri" else f"{x:.2f}")

    islemsiz = t["test_piyasada"] == 0
    s = [f"{sonuc['aday']} aday, olcut: {o}",
         f"{'Strateji':<40}{'Egitim':>8}{'Test':>8}{'E.sira':>8}{'T.sira':>10}"]
    for i, r in t.head(ilk).iterrows():
        sira = "islem yok" if islemsiz.loc[i] else str(r["test_sirasi"])
        s.append(f"{r['strateji'][:39]:<40}{f(r[f'egitim_{o}']):>8}{f(r[f'test_{o}']):>8}"
                 f"{r['egitim_sirasi']:>8}{sira:>10}")
    sp = "-" if sonuc["spearman"] is None else f"{sonuc['spearman']:+.2f}"
    if islemsiz.iloc[0]:
        secim = f"Egitimde en iyi: {sonuc['secilen']} -> testte HIC ISLEM YAPMADI (donem boyunca nakitte)"
    else:
        secim = (f"Egitimde en iyi: {sonuc['secilen']} -> testte {sonuc['secilenin_test_sirasi']}. sirada "
                 f"({sonuc['aday']} aday icinde)")
    s += ["", secim]
    if islemsiz.any():
        s.append(f"Testte hic islem yapmayan aday: {int(islemsiz.sum())}/{sonuc['aday']} "
                 "(Spearman sadece islem yapanlar uzerinden)")
    s.append(f"Egitim/test siralama uyumu (Spearman): {sp}  (1 = siralama aynen korundu, 0 = iliski yok)")
    return "\n".join(s)


if __name__ == "__main__":
    import sys

    from src.veri import yukle

    sembol = sys.argv[1] if len(sys.argv) > 1 else "THYAO.IS"
    df, _ = yukle(sembol, "2018-01-01", "2025-12-31")
    for sinif, p in IZGARALAR.items():
        print(f"\n== {sinif.__name__} ==")
        print(ozet_metni(egitim_test(df, izgara(sinif, p), "2023-01-01")))
