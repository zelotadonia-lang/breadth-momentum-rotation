"""Breadth-scaled, volatility-adjusted momentum rotation (bars-replay/v1).

The book holds three names. Every third scored bar each symbol is scored
by its 36h return divided by its own hourly volatility over the same
window, blended with the raw 8h return, so a steady climber outranks a
coin that jumped once and went quiet. Total exposure follows market
breadth: the share of symbols with a positive 36h return sets the base,
and the median 36h return tilts it further. A held name survives unless
a challenger beats its score by a clear margin, because a round trip
costs roughly 50bps and noise-driven swaps pay that toll for nothing.
Small rebalances are skipped, fresh buys stop near the end of the
72-bar window, and a late forced rotation keeps the trade count above
the eight-trade guardrail. Standard library only; no clock, no
randomness, no environment access, so replies are byte-identical
between runs on the same input.
"""

import json
import math
import sys

FAST, SLOW, TOP, EVERY = 8, 36, 3, 3
HYST = 0.35          # score margin a challenger must clear
MAX_W = 0.245        # per-symbol cap, under the 25% harness limit
BAND = 0.004         # ignore rebalances under 0.4% of equity
SLIP_BPS = 300


def ret(closes, k):
    if len(closes) <= k:
        return 0.0
    return closes[-1] / closes[-1 - k] - 1.0


def vol(closes, k):
    seg = closes[-k - 1:]
    if len(seg) < 3:
        return 0.01
    steps = [math.log(seg[i] / seg[i - 1]) for i in range(1, len(seg))]
    mean = sum(steps) / len(steps)
    var = sum((s - mean) ** 2 for s in steps) / len(steps)
    return max(math.sqrt(var), 0.001)


class Bot:
    def __init__(self, hello):
        self.symbols = [s["symbol"] for s in hello["symbols"]]
        self.scale = {s["symbol"]: (s["qty_scale"], s["price_scale"])
                      for s in hello["symbols"]}
        self.quote_scale = hello["capital"]["quote_scale"]
        self.warmup = hello.get("warmup_bars", 0)
        self.closes = {s: [] for s in self.symbols}
        self.latest = {}
        self.held = []
        self.last_exp = None
        self.fills = 0
        self.n = 0

    def value(self, symbol, qty):
        bar = self.latest.get(symbol)
        if bar is None or qty == 0:
            return 0
        qs, ps = self.scale[symbol]
        return qty * int(bar["c"]) * 10 ** self.quote_scale // 10 ** (qs + ps)

    def decide(self, batch):
        for bar in batch["bars"]:
            self.latest[bar["symbol"]] = bar
            self.closes[bar["symbol"]].append(int(bar["c"]))
        self.fills += sum(1 for f in batch.get("fills", [])
                          if f.get("status") == "filled")
        scored = batch["seq"] - self.warmup
        if scored < 0 or scored % EVERY:
            return []
        account = batch["account"]
        cash = int(account["cash_quote_units"])
        equity = int(account["equity_quote_units"])
        pos = {p["symbol"]: int(p["qty"]) for p in account["positions"]}
        if equity <= 0:
            return []

        slow = {s: ret(self.closes[s], SLOW) for s in self.symbols}
        score = {}
        for s in self.symbols:
            risk_adj = slow[s] / (vol(self.closes[s], SLOW) * math.sqrt(SLOW))
            score[s] = risk_adj + 4.0 * ret(self.closes[s], FAST)
        ranked = sorted(self.symbols, key=lambda s: -score[s])
        picks = ranked[:TOP]

        if self.held and set(picks) != set(self.held):
            weakest = min(self.held, key=lambda s: score[s])
            challengers = [s for s in picks if s not in self.held]
            if challengers and score[max(challengers, key=lambda s: score[s])] \
                    - score[weakest] < HYST \
                    and all(slow[s] > -0.04 for s in self.held):
                picks = list(self.held)

        breadth = sum(1 for s in self.symbols if slow[s] > 0) / len(self.symbols)
        med = sorted(slow.values())[len(slow) // 2]
        exposure = max(0.20, min(0.98, 0.15 + 0.75 * breadth + 2.0 * med))

        force = scored > 42 and self.fills < 8
        if force and set(picks) == set(self.held) and len(ranked) > TOP:
            weakest = min(picks, key=lambda s: score[s])
            picks = [s for s in picks if s != weakest] + [ranked[TOP]]

        if not force and set(picks) == set(self.held) \
                and self.last_exp is not None \
                and abs(exposure - self.last_exp) < 0.15:
            return []
        self.held = list(picks)
        self.last_exp = exposure

        weight = min(MAX_W, exposure / len(picks))
        target = {s: int(weight * equity) for s in picks}
        band = int(BAND * equity)
        orders = []
        for s in self.symbols:
            qty = pos.get(s, 0)
            cur = self.value(s, qty)
            want = target.get(s, 0)
            if qty > 0 and cur - want > band:
                sell_qty = qty if want == 0 else qty * (cur - want) // cur
                if sell_qty > 0:
                    orders.append(self.order("sell", s, "qty", sell_qty))
        if scored < 69:
            for s in picks:
                cur = self.value(s, pos.get(s, 0))
                gap = target[s] - cur
                if gap > band:
                    spend = min(gap, cash)
                    if spend > band:
                        orders.append(self.order(
                            "buy", s, "notional_quote_units", spend))
                        cash -= spend
        return orders

    def order(self, side, symbol, field, amount):
        self.n += 1
        return {"side": side, "client_id": f"o{self.n}", "symbol": symbol,
                field: str(amount), "max_slippage_bps": SLIP_BPS}


def main():
    bot = None
    out = sys.stdout
    for line in sys.stdin:
        line = line.strip()
        if not line:
            continue
        msg = json.loads(line)
        kind = msg.get("type")
        if kind == "hello":
            bot = Bot(msg)
        elif kind == "batch" and bot is not None:
            orders = bot.decide(msg)
            out.write(json.dumps({"type": "reply", "seq": msg["seq"],
                                  "orders": orders},
                                 separators=(",", ":")) + "\n")
            out.flush()
        elif kind == "done":
            return


if __name__ == "__main__":
    main()
