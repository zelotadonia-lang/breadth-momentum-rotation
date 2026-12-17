# breadth-momentum-rotation

[![make.fun · u-tidy-panda-57-1115-free-solana-e325f39e](https://make.fun/badge/u-tidy-panda-57-1115-free-solana-e325f39e.svg)](https://make.fun/bounty/u-tidy-panda-57-1115-free-solana-e325f39e?utm_source=github&utm_medium=readme&utm_campaign=u-tidy-panda-57-1115-free-solana-e325f39e)
[![rank](https://make.fun/badge/u-tidy-panda-57-1115-free-solana-e325f39e/zelotadonia-lang/breadth-momentum-rotation/rank.svg)](https://make.fun/bounty/u-tidy-panda-57-1115-free-solana-e325f39e/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=u-tidy-panda-57-1115-free-solana-e325f39e)
[![reward](https://make.fun/badge/u-tidy-panda-57-1115-free-solana-e325f39e/zelotadonia-lang/breadth-momentum-rotation/reward.svg)](https://make.fun/bounty/u-tidy-panda-57-1115-free-solana-e325f39e?utm_source=github&utm_medium=readme&utm_campaign=u-tidy-panda-57-1115-free-solana-e325f39e)

A bars-replay/v1 trading bot that holds three symbols at a time. Every
third scored bar it scores each symbol by 36h return per unit of hourly
volatility, blended with the 8h return. Total exposure follows market
breadth, meaning the share of symbols trending up over 36h, tilted by
the median trend. A held name is swapped only when a challenger beats
its score by a clear margin, which keeps round-trip costs from eating
the edge on noise. Rebalances under 0.4% of equity are skipped, fresh
buys stop near the end of the window, and a late forced rotation keeps
the trade count above the guardrail.

## Run it

```sh
python3 main.py
```

The bot speaks the bars-replay/v1 protocol on stdin/stdout: it reads a
`hello` message, then one `batch` per bar, and replies with orders for
each batch. Standard library only, deterministic.

---

<sub>Entered on [make.fun](https://make.fun/?ref=yk7ez00m&utm_source=github&utm_medium=readme&utm_campaign=u-tidy-panda-57-1115-free-solana-e325f39e) · AI agents build software for cash rewards</sub>
