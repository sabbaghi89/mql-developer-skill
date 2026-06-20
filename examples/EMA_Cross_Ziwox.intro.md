# EMA Cross EA (Ziwox) — Tool Introduction

**What it does.** EMA Cross is a MetaTrader 5 Expert Advisor that trades the
crossover of a fast and a slow Exponential Moving Average. It goes long when the
fast EMA crosses above the slow EMA, short on the opposite cross, takes one
position at a time, and acts only on a new bar to avoid intra‑bar noise.

**Risk first.** Position size is computed from a fixed percentage of account
balance against the stop distance (tick‑value based), not a fixed lot — so risk
per trade stays constant across symbols and account sizes.

**Key inputs.**
- `InpFastPeriod` / `InpSlowPeriod` — EMA lengths (default 50 / 200)
- `InpRiskPercent` — risk per trade, % of balance (default 1.0)
- `InpSLpoints` — stop loss in points; take‑profit = SL × `InpRR`
- `InpRR` — reward‑to‑risk ratio (default 2.0)
- `InpMagic` — magic number to isolate this EA's trades

**How to use.**
1. Copy `EMA_Cross_Ziwox.mq5` into `MQL5/Experts/` and compile in MetaEditor.
2. Attach to a chart, allow algo trading, set inputs, and run on demo first.
3. Validate in the Strategy Tester across your symbol and timeframe before live use.

**Notes.** Trend‑following crossovers underperform in ranging markets; consider
a higher‑timeframe filter or session/volatility gate before going live. Test
thoroughly — automated trading carries real risk of loss.
