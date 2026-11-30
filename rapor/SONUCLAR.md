# Backtest results

Generated 2026-11-30 18:36 UTC by `python -m src.rapor`. Period 2018-01-01 - 2025-12-31. Costs included (commission 0.15% + BSMV + slippage 0.05% per trade).
Benchmark: BIST 100 buy-and-hold; no deposit rate given.

> For research only, not investment advice.

## THYAO.IS

2000 trading days, 2018-01-02 - 2025-12-30.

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
