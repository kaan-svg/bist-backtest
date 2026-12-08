# BIST Backtest

[![tests](https://github.com/kaan-svg/bist-backtest/actions/workflows/tests.yml/badge.svg)](https://github.com/kaan-svg/bist-backtest/actions/workflows/tests.yml)

A backtesting engine for trading strategies on Borsa Istanbul (BIST) stocks, built step by step with tests.
Strategies are run on historical data with realistic costs and compared against simply holding the
stock, the BIST 100 index and a deposit rate.

The goal is not to find a strategy that "beats the market". It is to measure honestly, and to show
where backtests usually go wrong.

> ⚠️ **For research and learning only.** This is not investment advice and does not trade real money.
> Past performance does not predict future results, and backtests tend to overstate them
> (see *Pitfalls found so far*).

![Strategies vs holding the same stock across 20 stocks](rapor/hisseler.png)

![THYAO equity curves](rapor/sermaye.png)

Charts and all numbers are regenerated from the code by GitHub Actions (see *Results*). Numbers in this README
are from the run of 7 December 2026; later runs can differ slightly because Yahoo revises adjusted prices
when new dividends are paid. [`rapor/SONUCLAR.md`](rapor/SONUCLAR.md) always has the latest run.

## Usage

```bash
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
pytest

python -m src.veri THYAO.IS 2018-01-01 2025-12-31       # download + clean data
python -m src.olcutler THYAO.IS                          # strategies with performance metrics
python -m src.karsilastirma THYAO.IS --faiz 0.30         # vs BIST 100 and a deposit rate
```

Data comes from Yahoo Finance (BIST symbols end in `.IS`) and is cached in `data/`.
Tests use synthetic data and need no internet.

## How it works

```
veri.py          download, cache and clean prices
strateji.py      strategies: price data -> daily target position (0 = cash, 1 = stock)
motor.py         signals -> trades at next day's open -> daily returns, costs, equity curve
olcutler.py      annual return, volatility, Sharpe, max drawdown, trade statistics
karsilastirma.py comparison with BIST 100 buy-and-hold and a deposit rate
tarama.py        parameter search, train/test split (overfitting check)
walkforward.py   re-choose parameters every year with past data only, then apply for that year
evren.py         many stocks: liquidity-based selection, results across stocks
grafik.py        charts (equity curve, drawdown, strategies vs buy-and-hold)
rapor.py         markdown report, run by GitHub Actions
```

| Strategy | Rule |
|---|---|
| `al_tut` | Buy on the first day, hold to the end. The baseline every strategy must beat. |
| `hareketli_ortalama(kisa, uzun)` | Trend following: hold while the short moving average is above the long one. |
| `rsi(periyot, alt, ust)` | Mean reversion: buy when RSI falls below `alt` (oversold), sell when it rises above `ust`. |
| `momentum(pencere, esik)` | Trend following: hold while the return over the last `pencere` days is above `esik`. |

**Costs** are applied on every buy and every sell: commission (default 0.15%, a mid-range retail
rate), BSMV tax (5% of commission) and slippage (0.05%, an assumption). About 0.21% per trade in total;
all three are parameters.

## Pitfalls found so far

Each of these would have made the results look better than they are. Each is covered by a test.

1. **Trading at the signal day's close.** A signal computed from today's close cannot be traded at
   today's close: that price is only known after the market closes. The engine trades at the next
   day's open. A test checks that the gain between the two prices is *not* counted.
2. **Holiday rows in the data.** Yahoo returns rows for days the exchange was closed (bayram,
   New Year) with zero volume and a flat price: 22 such days for THYAO in 2018–2025. Left in, they
   count as real trading days with zero return, which lowers volatility and raises the Sharpe ratio,
   and lets a strategy "trade" on a closed day.
3. **A lookahead test that did not catch lookahead.** Every strategy is tested by changing future prices
   and checking that past signals stay the same. A deliberately cheating strategy (`shift(-1)`)
   *passed* the first version of that test, because it changed the future at a single point by a random
   amount. The test now changes the future at many points, both up and down, and the cheating strategy
   is caught. The test for the test is part of the suite.
4. **Mixing time scales.** The deposit-rate curve grew per trading day (252/year) while annual return was
   measured in calendar years, so a 30% rate looked like 31.2%. Both now use calendar time.
5. **The BIST 100 redenomination.** Two zeros were removed from the index on 27 July 2020. If the data
   source has not adjusted for it, the index appears to fall 99% in one day. One-day jumps larger than
   20× are treated as scale changes and earlier prices are rescaled.
6. **Nominal TL returns.** With deposit rates between roughly 8% and 50% over the period, a 40% annual
   return in TL can be no better than a bank deposit. Sharpe is computed with a zero risk-free rate by
   default, which flatters every strategy; the comparison with a deposit rate is reported separately.

7. **Choosing the stock after seeing its chart.** THYAO was picked because it is well known, and it rose
   about 16× in the period, which makes buy-and-hold hard to beat by construction. A fair test needs many
   stocks chosen before looking at their returns: `evren.py` takes the 20 most liquid names from
   `data/adaylar.csv` by 2017 trading value only. That list still has survivorship bias: every candidate
   is still listed today.

8. **Optimising on the same data you report.** With 81 parameter sets tried, the best one looked better
   than the index on 2018–2022 and worse on 2023–2025. Every parameter choice here is made on a train
   period and reported on a test period it has not seen; a test checks that changing test-period prices
   never changes the choice.

## Results

<!-- RESULTS -->
Results on real data are generated by GitHub Actions and saved in
[`rapor/SONUCLAR.md`](rapor/SONUCLAR.md): **Actions → rapor → Run workflow** downloads the data,
runs every strategy and commits the report, so the numbers always come from the code in this repo.
Locally: `python -m src.rapor --faiz 0.30`.

### First findings: THYAO, 2018–2025, costs included

| | Annual | Max drawdown | Sharpe | vs BIST 100 (annual) |
|---|---|---|---|---|
| THYAO buy-and-hold | +42.6% | −61% | 1.06 | +10.0 pts |
| Moving average 20/50 | +31.0% | −55% | 1.00 | −1.6 pts |
| Moving average 50/200 | +31.1% | −49% | 0.96 | −1.4 pts |
| Momentum (6 months) | +30.4% | −49% | 0.96 | −2.2 pts |
| RSI 14 (30/70) | +9.8% | −49% | 0.50 | −22.8 pts |
| **BIST 100 buy-and-hold** | **+32.6%** | **−32%** | **1.20** | — |

- **No strategy beat simply holding the BIST 100.** Every one earned less *and* had a deeper drawdown,
  even though they spent 40–60% of the time in cash.
- **RSI had the most winning trades (71%) and the worst result.** A few large losses outweighed many
  small gains; selling "overbought" stock in a steadily rising (largely inflation-driven) market missed
  most of the rise.
- **Momentum won only 26% of its 39 trades**, the usual pattern of trend following: many small losses,
  a few large gains.
- These are **nominal TL** returns over one stock and one period; see pitfalls 6 and 7.

### Parameter search: the best in the past was not the best afterwards

81 parameter sets were tried (`python -m src.tarama`). The best one per family was chosen on
2018–2022 only and then measured on 2023–2025, which it had never seen.

| | Sharpe, train 2018–22 | Sharpe, test 2023–25 |
|---|---|---|
| **BIST 100 buy-and-hold** | 1.37 | **0.97** |
| THYAO buy-and-hold | 1.22 | 0.76 |
| Best moving average (5/200) | **1.47** | 0.60 — 11th of 21 |
| Best momentum (252 days, 5%) | **1.72** | 0.74 — 3rd of 12 |
| Best RSI (14, 25/80) | 1.15 | no trade at all in 3 years |

- **On the train period, optimised strategies "beat the index"** (1.47 and 1.72 vs 1.37). Stopping here
  would give the usual backtest headline.
- **On the test period, none did** (0.60 and 0.74 vs 0.97).
- **Train rank barely predicts test rank:** Spearman +0.11 for moving averages, +0.14 for momentum,
  −0.36 for RSI. Choosing the "best" parameters mostly chose noise.
- **Momentum was the most stable**: 12-month windows ranked at the top in both periods, which matches
  the known 12-month momentum effect in the literature, but still trailed the index out of sample.
- **The best RSI settings never traded in 2023–2025**: RSI never fell below 25, so they stayed in cash
  for three years. The report shows these as "no trade" instead of ranking them last.

### Across 20 stocks: THYAO was not the exception

The 20 most liquid candidates by 2017 trading value (THYAO, GARAN, HALKB, ASELS, AKBNK, KRDMD, PETKM,
VAKBN, ISCTR, EKGYO, YKBNK, TCELL, EREGL, PGSUS, VESTL, TUPRS, KCHOL, SAHOL, ARCLK, BIMAS), 2018–2025,
costs included. BIST 100 buy-and-hold: +32.5% a year, Sharpe 1.20, max drawdown −32%.

| Strategy | Beat BIST 100 | Beat holding the same stock | Median annual | Median Sharpe | Median max drawdown |
|---|---|---|---|---|---|
| Buy-and-hold | 12 / 20 | — | +34.2% | 0.93 | −51% |
| Moving average 20/50 | 5 / 20 | **2 / 20** | +22.3% | 0.76 | −43% |
| Moving average 50/200 | 2 / 20 | **0 / 20** | +19.5% | 0.68 | −56% |
| Momentum (6 months) | 3 / 20 | **1 / 20** | +22.1% | 0.72 | −51% |
| RSI 14 (30/70) | 0 / 20 | **1 / 20** | +12.1% | 0.69 | −40% |

- **The strategies beat simply holding the same stock in 4 of 80 cases.** No family did consistently better.
- **They did not reliably cut drawdowns either**: the 50/200 crossover had a deeper median drawdown than
  buy-and-hold.
- **Holding one stock beat the index in 12 of 20 cases, but with more risk**: lower median Sharpe and a
  much deeper median drawdown than the index.
- **Two candidates had no data** (KOZAL, SODA), likely because of a merger or ticker change. Companies
  that leave the exchange drop out of the analysis on their own, which is exactly the survivorship
  bias described in pitfall 7.

## Roadmap

- [x] Data layer: download, cache, cleaning (holiday rows)
- [x] Strategy interface with automatic lookahead tests
- [x] Engine: next-day-open execution, costs
- [x] Metrics and comparison with BIST 100 and a deposit rate
- [x] RSI and momentum strategies
- [x] Parameter search
- [x] Overfitting check: train/test split
- [x] Walk-forward (yearly re-selection, 2021–2025)
- [x] Multiple stocks (20 chosen by 2017 liquidity)
- [ ] Portfolio (holding several stocks at once)
- [x] Charts: equity curve, drawdown, results across stocks
