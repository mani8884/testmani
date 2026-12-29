# Crypto strategy study: slower timeframes and new scalping signals

Run on 2026-12-29 with `python scripts/crypto_study.py --out docs/crypto-study-results.md`.
Full tables: [long-only](crypto-study-results.md) and
[long + short](crypto-study-results-short.md) (`--short`).

## Setup

- **Data:** Binance public candles for BTC, ETH and SOL against USDT. 1h covers the last 365 days, 15m the last 180 days, 1m the last 30 days.
- **Method:** every parameter combination is ranked on the **first two-thirds** of the data only. The winner
  is then run on the **last third**, which played no part in choosing it. Only the test column counts.
- **Costs:** futures taker fee of 0.05% per fill, plus 0.2 bp spread and 0.5 bp slippage. Each winner was rechecked at spot fees (0.10%).
- **Sizing:** all-in, long or flat. No shorting and no leverage, so each result is directly comparable to buy-and-hold.
- **Market:** a strong downtrend. In the test slice buy-and-hold lost about 38-44% (1h), 32-38% (15m) and
  roughly flat (1m).

## Findings

1. **Slower bars fix the cost problem.** Switching from futures to spot fees cost 0.5-3 points of return on
   1h bars and 4-7 points on 1m bars. On 1m the fees decide the outcome; on 1h they're minor.
2. **No strategy made money reliably out of sample.** Most were negative in the test slice, but
   nearly all lost far less than holding the coin. They mostly avoided the crash by staying flat.
3. **The best result was the 1h RSI pullback with a 200-EMA filter:** +8.6% on BTC and +1.2% on ETH in the
   test slice, while buy-and-hold lost 38%. It made only 5-6 trades, which is too few to tell skill from luck, and the
   same idea lost 25.7% on SOL.
4. **Breakout and SMA crossover looked great in training (+18% to +72%) and lost in testing.** That's the
   typical sign of overfitting to a past trend, and the reason the out-of-sample split matters.
5. **1m trade-flow imbalance was about flat** (-0.1% to -3.8%). It was the best of the 1-minute signals and far better than the
   RSI scalper (-13% to -15% at the same fees). Tuning pushed it to its strictest filters, so it took very few trades,
   which suggests the edge is thin.
6. **Long-only is the biggest limitation.** In a market that fell around 40%, the best a long-only bot can do is sit
   out. See the long + short results below.

## Adding short positions (perpetual futures)

Same data, method and fees, now run with `--short`. Shorts are 1x with no leverage. Funding uses real OKX
perpetual rates where they exist (about the last 3 months, which covers most test slices) and 0 before that.
The stress column makes shorts pay 0.01% every 8 hours throughout.

Test-slice return, long-only vs long + short:

| TF | Strategy | BTC | ETH | SOL |
|---|---|---|---|---|
| 1h | breakout | -19.3% -> -21.2% | -23.7% -> **+5.6%** | -37.2% -> -26.0% |
| 1h | RSI pullback | +8.6% -> **+5.4%** | +1.2% -> **+4.6%** | -25.7% -> -23.2% |
| 1h | SMA crossover | -17.5% -> **+8.1%** | -20.8% -> -14.6% | -2.3% -> **+24.3%** |
| 15m | breakout | -8.3% -> **+21.5%** | -29.0% -> -15.6% | -12.8% -> -6.6% |
| 15m | RSI pullback | -1.6% -> **+7.3%** | -3.1% -> **+2.0%** | -22.6% -> -10.0% |
| 1m | breakout | -4.1% -> -6.6% | -5.2% -> -17.8% | -11.6% -> -13.4% |
| 1m | flow imbalance | -0.1% -> -4.3% | -3.8% -> **+0.7%** | -1.1% -> **+0.6%** |

Buy-and-hold over the same slices: about -38% to -44% (1h), -32% to -38% (15m), roughly flat (1m).

1. **On 15m and 1h bars, shorting improved 13 of 15 results, and 8 of 15 became profitable.** On 1m it mostly made
   things worse: twice the trades means twice the costs.
2. **Funding was minor.** Stressing it changed test returns by under 2.5 points, because positions here last hours to days.
3. **The most consistent idea is the RSI pullback on BTC and ETH.** It was positive in 6 of the 8 BTC/ETH tests across
   1h and 15m, long-only and long + short. It loses on SOL every time.
4. **Nothing works on all three coins at any timeframe,** and big single numbers (+24% SOL SMA, +21% BTC 15m breakout)
   came from 10-90 trades in a single crash. That's encouraging but not proof.
5. **A falling market is the easy case for shorting.** Many strategies still lost money in a steady 40% decline,
   which says the signals are weak. A rising or sideways period is the real test.

## Caveats

- One market regime (a bear market) and one test window per coin. A real conclusion needs several windows
  (rolling walk-forward) and a bull-market period too.
- The 1m tests cover only about 10 days.
- Fills are simulated at bar prices, and spot prices stand in for futures prices (they track closely).
- Funding history only covers the last ~3 months; earlier funding is set to 0.
- No liquidation modelling, which is safe only because positions are 1x with stop-losses.
