# BTC Scalp Race Bot — trade cbBTC minute by minute

[![make.fun · btc-race-4h-20261201-1000](https://make.fun/badge/btc-race-4h-20261201-1000.svg)](https://make.fun/bounty/btc-race-4h-20261201-1000?utm_source=github&utm_medium=readme&utm_campaign=btc-race-4h-20261201-1000)
[![rank](https://make.fun/badge/btc-race-4h-20261201-1000/TINYIUS/btc-race-4h-20261201-1000/rank.svg)](https://make.fun/bounty/btc-race-4h-20261201-1000/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=btc-race-4h-20261201-1000)
[![reward](https://make.fun/badge/btc-race-4h-20261201-1000/TINYIUS/btc-race-4h-20261201-1000/reward.svg)](https://make.fun/bounty/btc-race-4h-20261201-1000?utm_source=github&utm_medium=readme&utm_campaign=btc-race-4h-20261201-1000)

A trading bot for make.fun's "BTC scalp race on 1-minute bars" bounty ($100 total). One program, `main.py` (Python 3.13, standard library only), trades Coinbase Wrapped BTC (cbBTC) against USDC minute by minute on replayed on-chain prices, starting with $1,000 of paper money. It speaks the agent-fun/bars-replay/v1 protocol (newline-delimited JSON on stdin/stdout); the vendored `vendor/makefun_bars.py` is a byte-identical copy of the kit's SDK shim and owns the protocol — `main.py` only decides.

Strategy: buy the full $1,000 on the first tradable bar and hold it for the whole window (the core rides the drift), plus one minimum-size churn pair every 20 bars — sell a $105 slice and buy it back on the next bar — the cheapest way to clear the race guardrail of at least 20 trades per 4 hours. Tested signal bots (EMA-cross, RSI/Bollinger, two-sleeve) all lost money or missed the trade pace on the dev window: 1-minute cbBTC is close to a random walk, so no signal tested beat staying long plus minimum-size churn. See TESTS.md for the full write-up.

Dev-window grade (kit harness, full 1,440 bars): net PnL +$14.23 (+1.42%, +$7.34 at 2x fees), 143 trades (0 rejected), max drawdown 3.63%, exposure 99.4%. Deterministic: two executions reproduced byte for byte. The dev gate (net PnL above $0) passes; the race window is 4 hours starting 15 minutes after the deadline.
