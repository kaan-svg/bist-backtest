"""Rapor grafikleri (PNG): sermaye egrisi, dusus ve hisse bazinda fark.

Rapor is akisi bunlari rapor/ klasorune kaydeder, README de gosterir.
Renkler sabit sirada atanir ve renk korlugu icin dogrulanmistir; her cizginin ucunda
dogrudan etiket vardir, yani kimlik sadece renge bagli degildir.
"""
import matplotlib

matplotlib.use("Agg")   # ekran olmadan (GitHub Actions) calismasi icin
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.ticker import FuncFormatter, LogLocator, NullFormatter  # noqa: E402

# Kategorik renkler (sabit sira): mavi, turuncu, camgobegi, mor
RENKLER = ["#257de0", "#f47230", "#00b894", "#6a4ce2"]
METIN, IKINCIL, IZGARA, ZEMIN = "#191919", "#666666", "#e6e6e6", "#ffffff"


def _eksen(ax):
    ax.set_facecolor(ZEMIN)
    for k in ("top", "right"):
        ax.spines[k].set_visible(False)
    for k in ("left", "bottom"):
        ax.spines[k].set_color(IZGARA)
    ax.tick_params(colors=IKINCIL, labelsize=9, length=0)
    ax.grid(axis="y", color=IZGARA, linewidth=0.8)
    ax.set_axisbelow(True)


def _baslik(fig, baslik, alt):
    fig.text(0.06, 0.95, baslik, fontsize=13, fontweight="bold", color=METIN, ha="left", va="top")
    fig.text(0.06, 0.895, alt, fontsize=9.5, color=IKINCIL, ha="left", va="top")


def _uc_etiketleri(ax, seriler, bicim):
    """Cizgi uclarina etiket; ust uste binenleri dikey olarak araliklandirir."""
    uclar = sorted(((s.iloc[-1], ad) for ad, s in seriler.items()), reverse=True)
    y0, y1 = ax.get_ylim()
    log = ax.get_yscale() == "log"
    import math
    donus = (lambda v: math.log10(v)) if log else (lambda v: v)
    ters = (lambda v: 10 ** v) if log else (lambda v: v)
    aralik = (donus(y1) - donus(y0)) * 0.055
    son = None
    for deger, ad in uclar:
        y = donus(deger)
        if son is not None and son - y < aralik:
            y = son - aralik
        son = y
        x = seriler[ad].index[-1]
        ax.annotate(f"{ad}  {bicim(deger)}", xy=(x, deger), xytext=(x, ters(y)),
                    textcoords="data", xycoords="data", fontsize=9, color=METIN, va="center",
                    ha="left", annotation_clip=False)


def sermaye_grafigi(seriler, yol, baslik, alt):
    """seriler: {ad: baslangici 1 olan sermaye serisi}. Log olcek: buyume oranlari karsilastirilabilir."""
    fig, ax = plt.subplots(figsize=(9, 4.8), dpi=150)
    fig.patch.set_facecolor(ZEMIN)
    _eksen(ax)
    for (ad, s), renk in zip(seriler.items(), RENKLER):
        ax.plot(s.index, s.values, color=renk, linewidth=2, label=ad, solid_capstyle="round")
    ax.set_yscale("log")
    ax.yaxis.set_major_locator(LogLocator(base=10, subs=(1, 2, 5)))
    ax.yaxis.set_major_formatter(FuncFormatter(lambda v, _: f"{v:g}x"))
    ax.yaxis.set_minor_formatter(NullFormatter())
    _uc_etiketleri(ax, seriler, lambda v: f"{v:.1f}x")
    ax.legend(loc="upper left", frameon=False, fontsize=9, labelcolor=METIN)
    fig.subplots_adjust(left=0.07, right=0.74, top=0.82, bottom=0.08)
    _baslik(fig, baslik, alt)
    fig.savefig(yol, facecolor=ZEMIN)
    plt.close(fig)


def dusus_grafigi(seriler, yol, baslik, alt):
    """seriler: {ad: dusus serisi (0 ve negatif)}. En derin dusus aciklama kutusunda yazar;
    cizgilerin uzerine etiket koymak, gercek veride etiketleri cizgilerle cakistiriyordu."""
    fig, ax = plt.subplots(figsize=(9, 3.8), dpi=150)
    fig.patch.set_facecolor(ZEMIN)
    _eksen(ax)
    for (ad, s), renk in zip(seriler.items(), RENKLER):
        ax.plot(s.index, s.values, color=renk, linewidth=1.6, label=f"{ad} (en derin {s.min():.0%})")
    ax.axhline(0, color=IKINCIL, linewidth=0.8)
    ax.yaxis.set_major_formatter(FuncFormatter(lambda v, _: f"{v:.0%}"))
    ax.set_ylim(min(s.min() for s in seriler.values()) * 1.08, 0.03)
    ax.legend(loc="lower left", bbox_to_anchor=(0, 1.0), frameon=False, fontsize=9, labelcolor=METIN,
              ncol=len(seriler), borderaxespad=0.2)
    fig.subplots_adjust(left=0.08, right=0.97, top=0.72, bottom=0.1)
    _baslik(fig, baslik, alt)
    fig.savefig(yol, facecolor=ZEMIN)
    plt.close(fig)


def fark_grafigi(farklar, yol, baslik, alt):
    """farklar: {strateji: [her hisse icin yillik getiri farki]}. Satir basina noktalar, 0 cizgisi."""
    adlar = list(farklar)
    fig, ax = plt.subplots(figsize=(9, 0.9 + 0.75 * len(adlar)), dpi=150)
    fig.patch.set_facecolor(ZEMIN)
    _eksen(ax)
    ax.grid(axis="y", visible=False)
    ax.grid(axis="x", color=IZGARA, linewidth=0.8)
    for i, ad in enumerate(adlar):
        x = farklar[ad]
        ust = sum(v > 0 for v in x)
        ax.scatter(x, [i] * len(x), s=46, color=RENKLER[0], alpha=0.75, edgecolors=ZEMIN, linewidths=1.5,
                   zorder=3)
        ax.annotate(f"{ust}/{len(x)} hissede al-tut'u geçti", xy=(1.01, i), xycoords=("axes fraction", "data"),
                    fontsize=9, color=METIN, va="center")
    ax.axvline(0, color=METIN, linewidth=1)
    ax.set_yticks(range(len(adlar)))
    ax.set_yticklabels(adlar, fontsize=9, color=METIN)
    ax.invert_yaxis()
    ax.xaxis.set_major_formatter(FuncFormatter(lambda v, _: f"{v:+.0%}"))
    ax.set_ylim(len(adlar) - 0.5, -0.5)
    fig.subplots_adjust(left=0.27, right=0.8, top=1 - 1.0 / (0.9 + 0.75 * len(adlar)), bottom=0.12)
    _baslik(fig, baslik, alt)
    fig.savefig(yol, facecolor=ZEMIN)
    plt.close(fig)
