| TF | Strategy | Coin | Combos | Train ret | **Test ret** | Test, shorts pay 0.01%/8h | Top-5 test median | Test buy&hold | Test trades (L/S) | Win | PF | Best params (chosen on train only) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 1h | breakout | BTC | 324 | +43.6% | **-21.2%** | -21.9% | -21.3% | -38.6% | 66 (29/38) | 32% | 0.80 | entry_period=20, exit_period=50, volume_mult=1.5, trend_ema=0, stop_loss_pct=0.06, take_profit_pct=0.06 |
| 1h | breakout | ETH | 324 | +149.9% | **+5.6%** | +4.9% | +6.9% | -37.5% | 74 (34/41) | 34% | 1.05 | entry_period=20, exit_period=20, volume_mult=0, trend_ema=0, stop_loss_pct=0.12, take_profit_pct=0.06 |
| 1h | breakout | SOL | 324 | +158.6% | **-26.0%** | -25.9% | -24.2% | -43.9% | 54 (26/29) | 30% | 0.72 | entry_period=20, exit_period=50, volume_mult=1.5, trend_ema=0, stop_loss_pct=0.12, take_profit_pct=0.12 |
| 1h | ema_rsi_scalp | BTC | 288 | +21.4% | **+5.4%** | +4.6% | +5.4% | -38.6% | 20 (6/14) | 70% | 1.22 | ema_period=200, rsi_period=14, oversold=25, exit_rsi=75, stop_loss_pct=0.05 |
| 1h | ema_rsi_scalp | ETH | 288 | +8.7% | **+4.6%** | +4.5% | +4.5% | -37.5% | 9 (3/6) | 56% | 1.69 | ema_period=50, rsi_period=14, oversold=25, exit_rsi=75, stop_loss_pct=0.02, max_hold_bars=24 |
| 1h | ema_rsi_scalp | SOL | 288 | +11.6% | **-23.2%** | -23.4% | -22.4% | -43.9% | 117 (46/72) | 50% | 0.73 | ema_period=50, rsi_period=7, oversold=35, exit_rsi=75, stop_loss_pct=0.02, max_hold_bars=24 |
| 1h | sma_crossover | BTC | 18 | +43.7% | **+8.1%** | +5.9% | +7.6% | -38.6% | 28 (14/14) | 25% | 1.19 | fast=10, slow=200, stop_loss_pct=0.03 |
| 1h | sma_crossover | ETH | 18 | +41.1% | **-14.6%** | -15.5% | -18.7% | -37.5% | 40 (20/21) | 18% | 0.76 | fast=10, slow=200, stop_loss_pct=0.03 |
| 1h | sma_crossover | SOL | 18 | +50.5% | **+24.3%** | +23.6% | +18.0% | -43.9% | 10 (5/6) | 30% | 1.95 | fast=50, slow=200, stop_loss_pct=0.03 |
| 15m | breakout | BTC | 324 | +0.6% | **+21.5%** | +21.2% | +15.2% | -37.7% | 87 (38/50) | 44% | 1.22 | entry_period=20, exit_period=50, volume_mult=1.5, trend_ema=0, stop_loss_pct=0.05, take_profit_pct=0.06 |
| 15m | breakout | ETH | 324 | -6.9% | **-15.6%** | -15.7% | -17.7% | -31.6% | 77 (34/43) | 29% | 0.85 | entry_period=50, exit_period=50, volume_mult=1.5, trend_ema=0, stop_loss_pct=0.02, take_profit_pct=0.06 |
| 15m | breakout | SOL | 324 | +18.5% | **-6.6%** | -6.7% | -6.6% | -38.0% | 70 (28/43) | 21% | 0.88 | entry_period=100, exit_period=20, volume_mult=0, trend_ema=0, stop_loss_pct=0.01, take_profit_pct=0.06 |
| 15m | ema_rsi_scalp | BTC | 288 | -0.1% | **+7.3%** | +7.3% | +5.8% | -37.7% | 15 (4/11) | 60% | 1.81 | ema_period=50, rsi_period=14, oversold=25, exit_rsi=75, stop_loss_pct=0.03, max_hold_bars=64 |
| 15m | ema_rsi_scalp | ETH | 288 | +8.5% | **+2.0%** | +1.9% | +2.0% | -31.6% | 17 (5/12) | 59% | 1.20 | ema_period=50, rsi_period=14, oversold=25, exit_rsi=75, stop_loss_pct=0.03, max_hold_bars=64 |
| 15m | ema_rsi_scalp | SOL | 288 | +6.6% | **-10.0%** | -10.0% | -10.0% | -38.0% | 14 (6/8) | 43% | 0.49 | ema_period=50, rsi_period=14, oversold=25, exit_rsi=75, stop_loss_pct=0.03, max_hold_bars=64 |
| 1m | breakout | BTC | 288 | -11.5% | **-6.6%** | -6.6% | -9.2% | +2.2% | 104 (52/52) | 32% | 0.78 | entry_period=60, exit_period=30, volume_mult=2, trend_ema=0, stop_loss_pct=0.006, take_profit_pct=0.012, max_hold_bars=120 |
| 1m | breakout | ETH | 288 | -12.4% | **-17.8%** | -17.8% | -17.3% | -0.6% | 106 (47/59) | 23% | 0.49 | entry_period=60, exit_period=30, volume_mult=2, trend_ema=200, stop_loss_pct=0.006, take_profit_pct=0.012, max_hold_bars=120 |
| 1m | breakout | SOL | 288 | -8.8% | **-13.4%** | -13.4% | -13.4% | -1.0% | 116 (59/57) | 28% | 0.62 | entry_period=60, exit_period=30, volume_mult=0, trend_ema=0, stop_loss_pct=0.006, take_profit_pct=0.012, max_hold_bars=120 |
| 1m | flow_imbalance | BTC | 384 | +0.5% | **-4.3%** | -4.3% | -4.4% | +2.2% | 40 (14/26) | 32% | 0.59 | window=10, entry_ratio=0.7, exit_ratio=0.4, volume_mult=2.0, trend_ema=200, stop_loss_pct=0.006, take_profit_pct=0.012, max_hold_bars=120 |
| 1m | flow_imbalance | ETH | 384 | +0.1% | **+0.7%** | +0.7% | +0.6% | -0.6% | 10 (8/2) | 50% | 1.35 | window=10, entry_ratio=0.7, exit_ratio=0.4, volume_mult=2.0, trend_ema=200, stop_loss_pct=0.006, take_profit_pct=0.012, max_hold_bars=120 |
| 1m | flow_imbalance | SOL | 384 | +0.8% | **+0.6%** | +0.6% | +0.4% | -1.0% | 24 (12/12) | 42% | 1.19 | window=10, entry_ratio=0.7, exit_ratio=0.4, volume_mult=2.0, trend_ema=200, stop_loss_pct=0.003, take_profit_pct=0.012, max_hold_bars=120 |
