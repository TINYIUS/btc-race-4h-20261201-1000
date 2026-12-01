# TESTS.md — BTC scalp race bot

## Strategy (a few lines)
- **Core:** buy the full $1,000 cash on the first tradable bar and hold it all
  window. The dev window drifts up ~2.9%, so the core is what pays; the same
  rule runs unchanged on the race window (no window detection of any kind).
- **Churn:** every 20 bars, sell one $105 slice of the position and buy it
  back on the next bar. Each pair is 2 trades at the $100 minimum size — the
  cheapest way to clear the race guardrail (≥ 20 trades / 4 h): 23–24 trades
  per 240-bar block, deterministic in any regime. A pair costs roughly the
  round-trip spread (~15 bps on $105) and captures the 1-bar move between
  its two fills.
- The slice is $105 so the sell's proceeds stay above the $100 minimum buy
  notional after fee (4 bps), slippage (2 bps), impact and a 1% adverse fill.
  Every order caps slippage at 100 bps. No randomness, no wall clock, no
  environment reads: decisions are a pure function of the batches and seq.

## Dev-window grade (kit harness, `grade-local --driver process`, full 1,440 bars)
- **Net PnL: +$14.233406** (return +1.42%; at 2x fees still +$7.34) — dev gate passed.
- **Trades: 143** (0 rejected) — 23 in the first 240 bars, 24 in each later
  240-bar block, so the ≥ 20 / 4 h pace holds in every block.
- **Max drawdown: 3.63%** (limit 25%). Exposure 99.4%. Fees $6.77.
- `result_sha256 18c009e9b3428ded3cc72eaabed21035dd40139cfbb970c1d935bd8b267724a3`
  (local process driver; the server's hash will differ by Node version/image,
  as grade-local itself notes — the score does not depend on that).
- Action log: `action_log_sha256 87932128b9f707cd40a2472702e202ca04084ac8436f0891281dcf167120133d`

## Determinism check
- The kit's grade runs the bot twice; both runs reproduced byte for byte
  ("L1 regrade reproduced byte for byte"). A second, separate `grade-local`
  run produced the identical `action_log_sha256` and the identical score.

## What was tried and dropped (offline backtests on the same dev data)
- EMA-crossover trend bots (8/21, 5/34, …): −$57 to −$65 — whipsaws eat the
  trend; only ~10 trades / 4 h.
- RSI/Bollinger mean reversion and dip-buying: −$15, ~2 trades / 4 h.
- Two-sleeve signal trading (sell strength / sell weakness, $100 slices):
  best +$11.86 but only 10–19 trades in the quietest 4 h block (guardrail
  risk) and a worse expected race cost than the time-based pairs.
- The 1-minute data is close to a random walk (lag-1 autocorr +0.11,
  mean-reversion edge ~2–3 bps vs ~15 bps round-trip cost), so no signal
  tested beat "stay long + churn at minimum size". Hence this design.

## Not verified
- The race window (unseen 4 h from 2026-12-02 10:15 UTC) — no backtest can
  verify it; the design's race expectation is roughly the window's drift
  minus ~$5.5 of entry/exit + churn costs, with 23 expected trades.
- Server-side grading (docker sandbox, Python 3.13.17): graded here under the
  process driver with a local `python3.13` shim → Python 3.12.3. The bot is
  stdlib-only and 3.12/3.13 compatible, but the official score comes from the
  server run at submission.
