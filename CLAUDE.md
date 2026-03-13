# Prop Firm Equity Curve Simulation

## Hardcoded Parameters
- Account: $50,000
- Max DD: $2,000
- Eval target: $3,000
- Account cost: $97 per attempt

---

## Architecture Plan

### Files

```
eval_sim.py     — eval phase simulation
funded_sim.py   — funded phase simulation (payout logic TBD)
optimizer.py    — grid search over (rr, risk_pct) for each phase
```

---

### eval_sim.py

Random walk with edge, terminates when a wall is hit or both pass conditions are met.

**Rules to model:**
- Drawdown mode: **EOD** — drawdown only checked at end of each day, not per-trade
- Max DD: $2,000
- Profit target: $3,000
- Consistency rule: best single day must be <= 50% of total profit. Does NOT bust the account — trader keeps trading additional days until the ratio resolves. Pass requires BOTH `equity >= $3k` AND `best_day / total_profit <= 0.50`.

**"Day" definition:** configurable number of trades (default: 10, suited for scalping).

**Sim loop per run:**
1. Trade N trades (one day)
2. Check EOD drawdown — if `peak - equity >= $2k`, bust
3. If `equity >= $3k`: check consistency — if met, pass; if not, continue trading
4. Repeat

**Returns per simulation:**
- `passed: bool`
- `trades: int` — total trades taken
- `days: int` — total days taken
- `consistency_days_added: int` — extra days after hitting $3k waiting for consistency

**Aggregate output:**
- Pass rate
- Trade/day stats split by pass vs fail
- Expected attempts to pass: `1 / pass_rate`
- Expected cost to get funded: `attempts × $97`

---

### funded_sim.py

Same random walk engine, different rules. Payout logic to be defined once prop firm terms are clarified.

**Rules to model:**
- Drawdown mode: **RealTime** — DD checked every trade
- Max DD: $2,000
- Profit split: 90%
- No consistency rule
- No fixed target — runs until account is blown

**Payout logic:** TBD

---

### optimizer.py

Grid search over `(rr, risk_pct)` for each phase independently, then combined.

**Eval objective:** maximize `pass_rate / expected_cost` (passes per dollar spent)

**Funded objective:** maximize `expected_lifetime_payout` (TBD once funded rules clear)

**Combined EV:**
```
net_ev = expected_lifetime_payout - (1/pass_rate * $97)
```

**Grid:**
- `rr` in [0.5 … 5.0]
- `risk_pct` in [0.1 … 1.0]
- `edge` fixed at 1%

**Output:** ranked table of `(rr, risk_pct, pass_rate, exp_cost, exp_payout, net_ev)`

---

## Data Flow

```
eval_sim.py   →  pass_rate, exp_attempts
funded_sim.py →  exp_lifetime_payout (TBD)
optimizer.py  →  calls both, computes net_ev, outputs ranked param grid
```

---

## Open Questions / Future
- Funded payout rules need clarification from prop firm platform
- May want to model re-funding cost after a funded account blows
