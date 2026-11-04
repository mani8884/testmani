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

## Design notes

- **No look-ahead:** signals computed on a bar's close execute at the **next bar's open**.
- **Stops** are checked intrabar against the low. A gap down fills at the worse open price.
- **Long-only** for now. The paper broker rejects short sales and overspending.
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

- [ ] Live market data feed (e.g. exchange WebSocket / REST polling)
- [ ] Live broker adapter (e.g. Alpaca for stocks, ccxt for crypto) implementing `Broker`
- [ ] More strategies (RSI mean reversion, breakout) and parameter sweeps
- [ ] Persistent trade log and alerting
- [ ] Kill switch / max daily loss guard before any live trading

## Disclaimer

This is educational software. Backtest results do not predict future returns. Trading carries
real risk of loss. Paper trade extensively before you connect real funds, and keep API keys in `.env`, never in git.
