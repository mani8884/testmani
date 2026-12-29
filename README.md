# tradingbot

A small, modular algorithmic trading bot written in Python. It starts in **paper trading** mode:
nothing touches real money until you add a live broker adapter yourself.

```
data  ──►  strategy  ──►  risk manager  ──►  broker (paper / live)
 bars       signals        sizing + stops      fills, cash, positions
```

## Quick start

Requires Python 3.11+. The core has no third-party dependencies.

```bash
# backtest on synthetic data
python -m tradingbot backtest

# backtest on your own OHLCV CSV with a config
cp config.example.toml config.toml
python -m tradingbot backtest --csv data/sample.csv --config config.toml -v

# run tests
python -m unittest -v
```

CSV format: `timestamp,open,high,low,close[,volume]`, with ISO-8601 timestamps.

## Scalping

Scalping means many small, short trades, often holding for minutes. The bot supports it with:

| Feature | Setting |
|---|---|
| Intraday bars (e.g. 1-minute CSVs; Sharpe is annualised from the bar spacing) | `periods_per_year` (optional) |
| Bid/ask spread and slippage charged on every fill | `spread_bps`, `slippage_bps` |
| Tight take-profit next to the stop-loss | `take_profit_pct`, `stop_loss_pct` |
| Time stop: exit after N bars | `max_hold_bars` |
| Daily loss limit: flatten and stop trading until the next day | `max_daily_loss_pct` |
| Cap on entries per day | `max_trades_per_day` |
| `ema_rsi_scalp` strategy: buys short RSI pullbacks while price is above a slow EMA | `[strategy]` |

```bash
# 1-minute synthetic data, ~2 weeks
python -m tradingbot backtest --config config.scalp.example.toml --interval 1 --bars 20000

# real crypto data: download 30 days of 1-minute candles from Binance (public, no API key)
python -m tradingbot download BTCUSDT --days 30
python -m tradingbot backtest --config config.scalp.example.toml --csv data/BTCUSDT_1m.csv
```

Downloaded data files are git-ignored.

### Strategies

| Name | Timeframe | Idea |
|---|---|---|
| `sma_crossover` | any | Fast/slow moving-average crossover |
| `ema_rsi_scalp` | 1m to 1h | Buy RSI pullbacks while price is above a slow EMA |
| `breakout` | any | Channel breakout with optional volume and trend filters |
| `flow_imbalance` | 1m | Buy when aggressive (taker) buyers dominate recent volume. This stands in for order-book imbalance, since historical order-book data isn't freely available |

### Short selling (perpetual futures)

Set `allow_short = true` under `[risk]` (see `config.futures.example.toml`). Strategies then also emit
`SHORT` and `COVER` signals; `BUY` and `SHORT` reverse an opposite position. Stops, targets and time stops
are mirrored for shorts. Positions are 1x (no leverage): a short is collateralised by account equity.

Funding payments, made every 8h on perpetual futures, can be modelled from real history:

```bash
python -m tradingbot download-funding BTCUSDT --days 120   # OKX public API, ~3 months kept
python -m tradingbot backtest --config config.futures.example.toml --csv data/BTCUSDT_1h.csv
```

With shorting off (the default) behaviour is exactly long-only, as before.

### Testing ideas without fooling yourself

`tradingbot.research.walk_forward` ranks every parameter combination on the first two-thirds
of the data, then reports the chosen settings on the last third, which played no part in choosing them.
Expect training results to look much better than test results; only the test results count.
See [docs/crypto-study.md](docs/crypto-study.md) for a full run on BTC, ETH and SOL.

**Costs decide whether scalping works.** On the same random data, the example scalper loses
about 5.5% with realistic crypto costs (0.04% fee, 1 bp spread, 0.5 bp slippage) and about 0.1% with none.
A 0.4% profit target leaves little room once roughly 0.1% per round trip goes to costs.
Set the cost inputs to what your exchange really charges, and prefer maker (limit-order) fees where possible.

Limits of bar-based backtests for scalping:
- When the stop and the target are both inside one bar, the backtest assumes the stop hit first. That's conservative, but it's a guess.
- Fills are simulated at bar prices. Real scalping needs order-book or tick data, limit orders, and low-latency execution, which are not built yet.

## Layout

| Path | Purpose |
|---|---|
| `tradingbot/models.py` | `Bar`, `Order`, `Fill`, `Position`, `Signal` |
| `tradingbot/data.py` | CSV loader + synthetic random-walk generator |
| `tradingbot/strategies/` | `Strategy` base class + `SMACrossover`; register new ones in `REGISTRY` |
| `tradingbot/risk.py` | Position sizing caps and stop-loss |
| `tradingbot/broker/` | `Broker` interface + `PaperBroker` simulator |
| `tradingbot/engine.py` | Main loop shared by backtests and (later) live runs |
| `tradingbot/metrics.py` | Return, max drawdown, Sharpe, win rate |
| `tradingbot/research.py` | Out-of-sample parameter search (`walk_forward`) |
| `tradingbot/download.py` | Binance candle and OKX funding-rate downloaders |
| `tradingbot/funding.py` | Perpetual-futures funding schedule |
| `scripts/crypto_study.py` | Runs every strategy x timeframe x coin through `walk_forward` |

## Design notes

- **No look-ahead:** signals computed on a bar's close execute at the **next bar's open**.
- **Stops** are checked intrabar against the low. A gap down fills at the worse open price.
- **Long-only by default.** Shorting must be enabled explicitly; the paper broker rejects overspending.
- Fees are charged on every fill (`fee_rate`).

## Adding a strategy

```python
from tradingbot.models import Bar, Signal
from tradingbot.strategies.base import Strategy

class MyStrategy(Strategy):
    def on_bar(self, bar: Bar) -> Signal:
        ...
        return Signal.HOLD
```

Add it to `REGISTRY` in `tradingbot/strategies/__init__.py`, then set `name = "my_strategy"` in your config.

## Roadmap

- [ ] Live market data feed (exchange WebSocket for trades / order book)
- [ ] Limit (maker) orders with queue-position-aware fill simulation for scalping
- [ ] Tick / order-book data backtesting
- [ ] Live broker adapter (e.g. Alpaca for stocks, ccxt for crypto) implementing `Broker`
- [ ] More strategies (RSI mean reversion, breakout) and parameter sweeps
- [ ] Persistent trade log and alerting
- [ ] Global kill switch and position reconciliation before any live trading

## Disclaimer

This is educational software. Backtest results do not predict future returns. Trading carries
real risk of loss. Paper trade extensively before you connect real funds, and keep API keys in `.env`, never in git.
