| TF | Strategy | Coin | Combos | Train ret | **Test ret** | Test @ spot fees | Top-5 test median | Test buy&hold | Test trades | Win | PF | Best params (chosen on train only) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 1h | breakout | BTC | 324 | +27.9% | **-19.3%** | -22.0% | -18.6% | -38.6% | 34 | 32% | 0.48 | entry_period=20, exit_period=10, volume_mult=1.5, trend_ema=0, stop_loss_pct=0.06, take_profit_pct=0.06 |
| 1h | breakout | ETH | 324 | +44.0% | **-23.7%** | -26.4% | -15.8% | -37.5% | 35 | 26% | 0.64 | entry_period=20, exit_period=50, volume_mult=0, trend_ema=0, stop_loss_pct=0.03, take_profit_pct=0.06 |
| 1h | breakout | SOL | 324 | +72.1% | **-37.2%** | -38.6% | -23.5% | -43.9% | 21 | 19% | 0.29 | entry_period=20, exit_period=50, volume_mult=1.5, trend_ema=0, stop_loss_pct=0.12, take_profit_pct=0.12 |
| 1h | ema_rsi_scalp | BTC | 288 | +2.2% | **+8.6%** | +8.0% | +8.6% | -38.6% | 6 | 100% | inf | ema_period=200, rsi_period=14, oversold=25, exit_rsi=75, stop_loss_pct=0.05 |
| 1h | ema_rsi_scalp | ETH | 288 | +5.8% | **+1.2%** | +0.7% | +1.2% | -37.5% | 5 | 80% | 1.23 | ema_period=200, rsi_period=14, oversold=25, exit_rsi=75, stop_loss_pct=0.05 |
| 1h | ema_rsi_scalp | SOL | 288 | +9.4% | **-25.7%** | -28.8% | -25.7% | -43.9% | 43 | 35% | 0.40 | ema_period=50, rsi_period=7, oversold=35, exit_rsi=75, stop_loss_pct=0.02, take_profit_pct=0.03, max_hold_bars=24 |
| 1h | sma_crossover | BTC | 18 | +18.3% | **-17.5%** | -18.7% | -16.1% | -38.6% | 14 | 7% | 0.28 | fast=10, slow=200, stop_loss_pct=0.03 |
| 1h | sma_crossover | ETH | 18 | +20.8% | **-20.8%** | -21.6% | -27.4% | -37.5% | 10 | 10% | 0.06 | fast=50, slow=200, stop_loss_pct=0.03 |
| 1h | sma_crossover | SOL | 18 | +27.2% | **-2.3%** | -2.7% | -9.7% | -43.9% | 5 | 20% | 0.83 | fast=50, slow=200, stop_loss_pct=0.03 |
| 15m | breakout | BTC | 324 | +12.4% | **-8.3%** | -10.2% | -8.6% | -37.7% | 20 | 25% | 0.36 | entry_period=100, exit_period=20, volume_mult=1.5, trend_ema=200, stop_loss_pct=0.01 |
| 15m | breakout | ETH | 324 | +9.8% | **-29.0%** | -31.0% | -25.5% | -31.6% | 29 | 21% | 0.23 | entry_period=50, exit_period=50, volume_mult=1.5, trend_ema=0, stop_loss_pct=0.05 |
| 15m | breakout | SOL | 324 | +25.7% | **-12.8%** | -14.2% | -11.6% | -38.0% | 16 | 25% | 0.45 | entry_period=100, exit_period=50, volume_mult=1.5, trend_ema=200, stop_loss_pct=0.05, take_profit_pct=0.06 |
| 15m | ema_rsi_scalp | BTC | 288 | +0.3% | **-1.6%** | -2.0% | -1.9% | -37.7% | 4 | 25% | 0.53 | ema_period=50, rsi_period=14, oversold=25, exit_rsi=75, stop_loss_pct=0.01 |
| 15m | ema_rsi_scalp | ETH | 288 | +11.4% | **-3.1%** | -3.6% | -3.1% | -31.6% | 5 | 40% | 0.34 | ema_period=50, rsi_period=14, oversold=25, exit_rsi=75, stop_loss_pct=0.03 |
| 15m | ema_rsi_scalp | SOL | 288 | +10.3% | **-22.6%** | -25.1% | -5.7% | -38.0% | 32 | 50% | 0.40 | ema_period=50, rsi_period=14, oversold=35, exit_rsi=75, stop_loss_pct=0.03, take_profit_pct=0.015 |
| 1m | breakout | BTC | 288 | -13.3% | **-4.1%** | -8.4% | -6.4% | +2.2% | 70 | 36% | 0.80 | entry_period=60, exit_period=30, volume_mult=2, trend_ema=0, stop_loss_pct=0.006, take_profit_pct=0.012, max_hold_bars=120 |
| 1m | breakout | ETH | 288 | -15.1% | **-5.2%** | -12.4% | -6.2% | -0.6% | 79 | 25% | 0.74 | entry_period=60, exit_period=30, volume_mult=2, trend_ema=0, stop_loss_pct=0.003, take_profit_pct=0.012, max_hold_bars=120 |
| 1m | breakout | SOL | 288 | -11.0% | **-11.6%** | -15.9% | -12.7% | -1.0% | 66 | 29% | 0.41 | entry_period=60, exit_period=30, volume_mult=2, trend_ema=200, stop_loss_pct=0.006, take_profit_pct=0.006, max_hold_bars=120 |
| 1m | flow_imbalance | BTC | 384 | -0.1% | **-0.1%** | -1.5% | +0.0% | +2.2% | 14 | 43% | 0.95 | window=10, entry_ratio=0.7, exit_ratio=0.4, volume_mult=2.0, trend_ema=200, stop_loss_pct=0.006, take_profit_pct=0.006, max_hold_bars=120 |
| 1m | flow_imbalance | ETH | 384 | -0.7% | **-3.8%** | -6.3% | -0.1% | -0.6% | 27 | 26% | 0.52 | window=10, entry_ratio=0.6, exit_ratio=0.4, volume_mult=2.0, trend_ema=200, stop_loss_pct=0.006, take_profit_pct=0.012, max_hold_bars=120 |
| 1m | flow_imbalance | SOL | 384 | +0.7% | **-1.1%** | -2.3% | -0.9% | -1.0% | 12 | 33% | 0.56 | window=10, entry_ratio=0.7, exit_ratio=0.4, volume_mult=2.0, trend_ema=200, stop_loss_pct=0.003, take_profit_pct=0.012, max_hold_bars=120 |
