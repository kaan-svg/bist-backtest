# Backtest results

Generated 2026-12-09 20:35 UTC by `python -m src.rapor`. Period 2018-01-01 - 2025-12-31. Costs included (commission 0.15% + BSMV + slippage 0.05% per trade).
Benchmark: BIST 100 buy-and-hold; no deposit rate given.

> For research only, not investment advice.

## THYAO.IS

2000 trading days, 2018-01-02 - 2025-12-30.

![Equity curves](sermaye.png)

![Drawdowns](dusus.png)

```
Strateji                                Toplam  Yillik   Vol  Sharpe MaksDusus Piyasada Islem Kazanan
-----------------------------------------------------------------------------------------------------
al_tut                                  +1604%    +43%   42%    1.06      -61%     100%     1    100%
hareketli_ortalama(kisa=20, uzun=50)     +763%    +31%   32%    1.00      -55%      56%    18     50%
hareketli_ortalama(kisa=50, uzun=200)    +772%    +31%   35%    0.96      -49%      59%     6     50%
rsi(periyot=14, alt=30, ust=70)          +111%    +10%   26%    0.50      -49%      41%     7     71%
momentum(pencere=126, esik=0.0)          +733%    +30%   34%    0.96      -49%      63%    39     26%
BIST 100 al-tut                          +851%    +33%   27%    1.20      -32%     100%     1    100%

Strateji                                 Yillik  Endekse gore  Faize gore   Beta  Korel.
----------------------------------------------------------------------------------------
al_tut                                   +42.6%        +10.0%           -   1.15    0.73
hareketli_ortalama(kisa=20, uzun=50)     +31.0%         -1.6%           -   0.71    0.58
hareketli_ortalama(kisa=50, uzun=200)    +31.1%         -1.4%           -   0.84    0.65
rsi(periyot=14, alt=30, ust=70)           +9.8%        -22.8%           -   0.38    0.39
momentum(pencere=126, esik=0.0)          +30.4%         -2.2%           -   0.79    0.62
BIST 100 al-tut                          +32.6%         +0.0%           -   1.00    1.00
```

Data notes:

- 22 tatil dolgusu gun silindi (hacim 0, fiyat sabit)

### Parameter search: train 2018-01-02 - 2022-12-30, test 2023-01-01 - 2025-12-30

The best parameters are chosen on the train period only, then measured on the test period.

```
Referans al_tut           Sharpe egitim 1.22, test 0.76
Referans BIST 100 al-tut  Sharpe egitim 1.37, test 0.97

== HareketliOrtalama ==
21 aday, olcut: sharpe
Strateji                                  Egitim    Test  E.sira    T.sira
hareketli_ortalama(kisa=5, uzun=200)        1.47    0.60       1        11
hareketli_ortalama(kisa=5, uzun=50)         1.43    0.61       2        10
hareketli_ortalama(kisa=10, uzun=200)       1.39    0.64       3         6
hareketli_ortalama(kisa=10, uzun=100)       1.38    0.39       4        15
hareketli_ortalama(kisa=50, uzun=200)       1.36    0.40       5        14

Egitimde en iyi: hareketli_ortalama(kisa=5, uzun=200) -> testte 11. sirada (21 aday icinde)
Egitim/test siralama uyumu (Spearman): +0.11  (1 = siralama aynen korundu, 0 = iliski yok)

== RSI ==
48 aday, olcut: sharpe
Strateji                                  Egitim    Test  E.sira    T.sira
rsi(periyot=14, alt=25, ust=80)             1.15       -       1 islem yok
rsi(periyot=14, alt=25, ust=75)             1.13       -       2 islem yok
rsi(periyot=21, alt=25, ust=70)             1.09       -       3 islem yok
rsi(periyot=14, alt=20, ust=80)             1.09       -       4 islem yok
rsi(periyot=14, alt=20, ust=75)             1.06       -       5 islem yok

Egitimde en iyi: rsi(periyot=14, alt=25, ust=80) -> testte HIC ISLEM YAPMADI (donem boyunca nakitte)
Testte hic islem yapmayan aday: 20/48 (Spearman sadece islem yapanlar uzerinden)
Egitim/test siralama uyumu (Spearman): -0.36  (1 = siralama aynen korundu, 0 = iliski yok)

== Momentum ==
12 aday, olcut: sharpe
Strateji                                  Egitim    Test  E.sira    T.sira
momentum(pencere=252, esik=0.05)            1.72    0.74       1         3
momentum(pencere=252, esik=0.1)             1.70    0.62       2         4
momentum(pencere=252, esik=0.0)             1.63    0.78       3         2
momentum(pencere=126, esik=0.05)            1.39    0.38       4         7
momentum(pencere=126, esik=0.0)             1.39    0.37       5         8

Egitimde en iyi: momentum(pencere=252, esik=0.05) -> testte 3. sirada (12 aday icinde)
Egitim/test siralama uyumu (Spearman): +0.14  (1 = siralama aynen korundu, 0 = iliski yok)
```

### Walk-forward: re-choose the parameters every year (2021-2025)

Each year the best parameters are chosen with all data before that year, then used for that year only. This is what someone actually using the strategy could have done.

```
== HareketliOrtalama ==
Yil   Secilen (gecmis veriyle)                    Strateji   Al-tut  BIST100
2021  hareketli_ortalama(kisa=5, uzun=20)             +38%     +54%     +26%
2022  hareketli_ortalama(kisa=5, uzun=20)            +337%    +616%    +199%
2023  hareketli_ortalama(kisa=5, uzun=200)            +63%     +63%     +36%
2024  hareketli_ortalama(kisa=5, uzun=50)              +2%     +23%     +32%
2025  hareketli_ortalama(kisa=5, uzun=200)            -16%      -2%     +14%

Birlesik 2021-2025     Yillik  Sharpe  MaksDusus
THYAO walk-forward     +52.5%    1.32       -36%
al-tut                 +84.2%    1.68       -27%
BIST 100 al-tut        +50.2%    1.59       -23%

Secilen parametre 5 yilda 3 kez degisti.

== RSI ==
Yil   Secilen (gecmis veriyle)                    Strateji   Al-tut  BIST100
2021  rsi(periyot=21, alt=25, ust=70)                 +14%     +54%     +26%
2022  rsi(periyot=14, alt=25, ust=80)                  +0%    +616%    +199%
2023  rsi(periyot=14, alt=25, ust=80)                  +0%     +63%     +36%
2024  rsi(periyot=14, alt=25, ust=80)                  +0%     +23%     +32%
2025  rsi(periyot=14, alt=25, ust=80)                  +0%      -2%     +14%

Birlesik 2021-2025     Yillik  Sharpe  MaksDusus
THYAO walk-forward      +2.7%    0.46       -11%
al-tut                 +84.2%    1.68       -27%
BIST 100 al-tut        +50.2%    1.59       -23%

Secilen parametre 5 yilda 1 kez degisti.

== Momentum ==
Yil   Secilen (gecmis veriyle)                    Strateji   Al-tut  BIST100
2021  momentum(pencere=20, esik=0.1)                   -7%     +54%     +26%
2022  momentum(pencere=252, esik=0.05)               +616%    +616%    +199%
2023  momentum(pencere=252, esik=0.05)                +63%     +63%     +36%
2024  momentum(pencere=252, esik=0.05)                +23%     +23%     +32%
2025  momentum(pencere=252, esik=0.05)                 -7%      -2%     +14%

Birlesik 2021-2025     Yillik  Sharpe  MaksDusus
THYAO walk-forward     +65.1%    1.49       -26%
al-tut                 +84.2%    1.68       -27%
BIST 100 al-tut        +50.2%    1.59       -23%

Secilen parametre 5 yilda 1 kez degisti.

```

## 20 stocks

Chosen by a rule fixed before looking at returns: the 20 most liquid names from `data/adaylar.csv` by average daily traded value in 2017. Known bias: every candidate still trades today (survivorship).

Stocks: THYAO, GARAN, HALKB, ASELS, AKBNK, KRDMD, PETKM, VAKBN, ISCTR, EKGYO, YKBNK, TCELL, EREGL, PGSUS, VESTL, KCHOL, TUPRS, SAHOL, ARCLK, BIMAS

No data: KOZAL.IS, SODA.IS

![Strategies vs holding the same stock](hisseler.png)

```
BIST 100 al-tut yillik: +32.5%

Strateji                                 Hisse  >Endeks  >Al-tut Med.yillik Med.Sharpe Med.dusus
------------------------------------------------------------------------------------------------
al_tut                                      20       12        -     +34.2%       0.93      -51%
hareketli_ortalama(kisa=20, uzun=50)        20        5        2     +22.1%       0.75      -43%
hareketli_ortalama(kisa=50, uzun=200)       20        2        0     +19.5%       0.68      -56%
rsi(periyot=14, alt=30, ust=70)             20        0        1     +12.1%       0.69      -40%
momentum(pencere=126, esik=0.0)             20        3        1     +21.9%       0.73      -51%
```

`>Endeks`: number of stocks where the strategy's annual return beat BIST 100 buy-and-hold. `>Al-tut`: number where it beat simply holding that same stock.

### Walk-forward across stocks

Same yearly re-selection on every stock; results over the combined test years.

```
Aile                 Hisse   >Al-tut   >Endeks  Med.WF yil.   Med.al-tut
------------------------------------------------------------------------
HareketliOrtalama       20         1         3       +23.2%       +55.4%
RSI                     20         0         0       +16.3%       +55.4%
Momentum                20         0         3       +32.6%       +55.4%
```
