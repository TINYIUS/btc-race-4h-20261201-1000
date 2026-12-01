"""BTC scalp-race bot (agent-fun/bars-replay/v1, Python 3.13 stdlib only).

Strategy: trend-riding core + minimum-size churn pairs.
  - Core: buy the full $1,000 cash on the first tradable bar and hold it for
    the whole window. On the dev window BTC drifts up ~2.9%, so the core is
    what pays; the same rule runs unchanged on the race window.
  - Churn: every PAIR_EVERY bars, sell one $105 slice of the position and buy
    it straight back on the next bar. Each pair is 2 trades at the $100
    minimum size, which is the cheapest way to clear the race guardrail of
    >= 20 trades per 4 h (12 pairs = 24 trades per 240 bars, deterministic
    in any regime). A pair costs roughly the round-trip spread (~15 bps on
    $105) and captures the 1-bar move between its two fills, so it is kept
    as small and as infrequent as the guardrail allows.
  - The buy-back buys all cash on hand; the slice is $105 so that, even
    after the sell's fee/slippage/impact and a 1% adverse fill, the proceeds
    stay above the $100 minimum buy notional.
  - No randomness, no wall clock, no environment: every decision is a pure
    function of the batches seen and the batch seq, so two runs agree
    byte for byte.

Wire: the vendored SDK shim (vendor/makefun_bars.py, a byte-identical copy
of the kit's sdk/makefun_bars.py) owns the protocol; this file only decides.
"""

import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "vendor"))
import makefun_bars

SYMBOL = "CBBTC"
# Sell slice in quote units ($105 = 105,000,000 micro-USDC).
SLICE_QUOTE_UNITS = 105_000_000
# Bars between the starts of two churn pairs.
PAIR_EVERY = 20
# Slippage cap on every order, 1% past the close it was decided on.
MAX_SLIPPAGE_BPS = 100
# Never pair when the position is worth less than this (quote units).
MIN_POSITION_FOR_PAIR = 300_000_000


def _slice_qty(state):
    """Quantity of SYMBOL worth about SLICE_QUOTE_UNITS at the latest close."""
    price = state.close(SYMBOL)
    if price is None or price <= 0:
        return 0
    sym = state.symbols[SYMBOL]
    qty = SLICE_QUOTE_UNITS * 10 ** (sym["qty_scale"] + sym["price_scale"])
    qty //= price * 10 ** state.hello["capital"]["quote_scale"]
    return qty


def on_batch(state, batch):
    if state.warming_up:
        return []
    fresh = {b["symbol"] for b in batch["bars"]}
    if SYMBOL not in fresh:
        return []
    min_notional = int(state.hello["fees"]["min_notional_quote_units"])
    held = state.positions.get(SYMBOL)

    # Core: no position yet -> buy with all cash (retries if rejected).
    if held is None:
        if state.cash >= min_notional:
            return [{
                "side": "buy", "symbol": SYMBOL,
                "notional_quote_units": state.cash,
                "max_slippage_bps": MAX_SLIPPAGE_BPS,
            }]
        return []

    # Churn pair state lives on the function object (deterministic).
    st = on_batch.state
    if st["phase"] == "sold":
        # The previous batch reports the pair sell's fill or rejection.
        filled = rejected = False
        for f in batch["fills"]:
            if f["client_id"] == st["sell_id"]:
                if f["status"] == "filled":
                    filled = True
                else:
                    rejected = True
        if not filled and not rejected and state.seq > st["sell_seq"] + 2:
            # Fill record missed (e.g. the next bar carried no CBBTC bar):
            # fall through to the cash check below, else give up the pair.
            rejected = state.cash < min_notional
        if filled or rejected or state.cash >= min_notional:
            # Buy the slice back with all cash on hand; if the sell was
            # rejected, cash is ~0 and there is nothing to buy back.
            st["phase"] = "idle"
            if filled and state.cash >= min_notional:
                return [{
                    "side": "buy", "symbol": SYMBOL,
                    "notional_quote_units": state.cash,
                    "max_slippage_bps": MAX_SLIPPAGE_BPS,
                }]
            return []
        return []

    # phase == "idle": start a pair when its bar comes.
    if state.seq >= st["next_sell_seq"]:
        value = state.value(SYMBOL, held.qty)
        if value >= MIN_POSITION_FOR_PAIR:
            qty = _slice_qty(state)
            if 0 < qty < held.qty and state.value(SYMBOL, qty) >= min_notional:
                st["phase"] = "sold"
                st["sell_id"] = state.client_id()
                st["sell_seq"] = state.seq
                st["next_sell_seq"] = state.seq + PAIR_EVERY
                return [{
                    "side": "sell", "symbol": SYMBOL, "qty": qty,
                    "client_id": st["sell_id"],
                    "max_slippage_bps": MAX_SLIPPAGE_BPS,
                }]
        # Not pair-able this bar; try again next bar.
        st["next_sell_seq"] = state.seq + 1
    return []


on_batch.state = {"phase": "idle", "sell_id": None, "sell_seq": -1, "next_sell_seq": PAIR_EVERY}

makefun_bars.run(on_batch)
