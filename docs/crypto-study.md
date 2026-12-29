# Crypto strategy study: slower timeframes and new scalping signals

Run on 2026-12-29 with `python scripts/crypto_study.py --out docs/crypto-study-results.md`.
Full table: [crypto-study-results.md](crypto-study-results.md).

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
   out. Allowing short positions (perpetual futures) is the obvious next experiment.

## Caveats

- One market regime (a bear market) and one test window per coin. A real conclusion needs several windows
  (rolling walk-forward) and a bull-market period too.
- The 1m tests cover only about 10 days.
- Fills are simulated at bar prices. Funding rates on perpetual futures are not modelled.
