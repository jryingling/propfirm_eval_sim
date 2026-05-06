#!/usr/bin/env python3
"""Prop firm evaluation phase simulator — MFF $50K Rapid Plan."""

import argparse
import numpy as np

# Hardcoded prop firm parameters
BALANCE      = 50_000
MAX_DD       = 2_000
EVAL_TARGET  = 3_000
ACCOUNT_COST = 125.6


def calc_win_rate(rr: float, edge: float) -> float:
    """WR = (1 + edge) / (1 + rr)"""
    return (1 + edge) / (1 + rr)


def simulate(
    rr: float,
    risk_pct: float,
    edge: float = 0.01,
    num_sims: int = 10_000,
    trades_per_day: int = 10,
) -> tuple:
    """
    Simulate eval phase runs, terminating each on bust or pass.

    EOD drawdown: DD only checked at end of each day.
    Consistency rule: best single day <= 50% of total profit to pass.
      Breaching this does not bust — trader keeps going until ratio resolves.

    Returns
    -------
    results        : list of dicts with keys:
                       passed, trades, days, consistency_days_added
    win_rate       : float
    risk_per_trade : float
    """
    win_rate         = calc_win_rate(rr, edge)
    risk_per_trade   = risk_pct * MAX_DD
    reward_per_trade = risk_per_trade * rr

    rng     = np.random.default_rng()
    results = []

    for _ in range(num_sims):
        equity     = 0.0
        eod_peak   = 0.0
        best_day   = 0.0
        trades     = 0
        days       = 0
        cons_days  = 0
        passed     = False

        while True:
            # --- simulate one day ---
            day_pnl = 0.0
            for _ in range(trades_per_day):
                trades += 1
                if rng.random() < win_rate:
                    day_pnl += reward_per_trade
                else:
                    day_pnl -= risk_per_trade
            equity += day_pnl
            days   += 1

            best_day = max(best_day, day_pnl)

            # --- EOD drawdown check ---
            if eod_peak - equity >= MAX_DD:
                break  # busted

            eod_peak = max(eod_peak, equity)

            # --- pass check ---
            if equity >= EVAL_TARGET:
                if best_day / equity <= 0.50:
                    passed = True
                    break
                else:
                    cons_days += 1  # over target but consistency not met, keep trading

        results.append({
            "passed":                    passed,
            "trades":                    trades,
            "days":                      days,
            "consistency_days_added":    cons_days,
        })

    return results, win_rate, risk_per_trade


def print_stats(label: str, values: list) -> None:
    if not values:
        print(f"  {label}: n/a")
        return
    arr = np.array(values)
    print(f"  {label} (n={len(arr):,}):  "
          f"min={arr.min():.0f}  median={np.median(arr):.0f}  "
          f"avg={arr.mean():.1f}  max={arr.max():.0f}")


def main():
    parser = argparse.ArgumentParser(
        description="Eval phase simulator — "
                    f"${BALANCE:,} account | ${MAX_DD:,} EOD DD | ${EVAL_TARGET:,} target"
    )
    parser.add_argument("--rr",             type=float, required=True)
    parser.add_argument("--risk-pct",       type=float, required=True,
                        help="Fraction of max DD to risk per trade, e.g. 0.5")
    parser.add_argument("--edge",           type=float, default=0.01)
    parser.add_argument("--num-sims",       type=int,   default=10_000)
    parser.add_argument("--trades-per-day", type=int,   default=10)
    args = parser.parse_args()

    results, win_rate, risk_per_trade = simulate(
        rr             = args.rr,
        risk_pct       = args.risk_pct,
        edge           = args.edge,
        num_sims       = args.num_sims,
        trades_per_day = args.trades_per_day,
    )

    passes    = [r for r in results if r["passed"]]
    fails     = [r for r in results if not r["passed"]]
    pass_rate = len(passes) / args.num_sims

    exp_attempts = 1 / pass_rate if pass_rate > 0 else float("inf")
    exp_cost     = exp_attempts * ACCOUNT_COST

    print(f"\n{'='*52}")
    print(f"  Eval Phase — {args.num_sims:,} simulations")
    print(f"{'='*52}")
    print(f"  Win rate:        {win_rate:.2%}  (RR={args.rr}, edge={args.edge:.1%})")
    print(f"  Risk/trade:      ${risk_per_trade:,.2f}  ({args.risk_pct:.0%} of ${MAX_DD:,} DD)")
    print(f"  Reward/trade:    ${risk_per_trade * args.rr:,.2f}")
    print(f"  Trades/day:      {args.trades_per_day}")
    print(f"\n  Passed:          {len(passes):,} / {args.num_sims:,}  ({pass_rate:.2%})")
    print(f"  Failed:          {len(fails):,} / {args.num_sims:,}  ({1-pass_rate:.2%})")

    print(f"\n  --- Trades to termination ---")
    print_stats("Pass", [r["trades"] for r in passes])
    print_stats("Fail", [r["trades"] for r in fails])

    print(f"\n  --- Days to termination ---")
    print_stats("Pass", [r["days"] for r in passes])
    print_stats("Fail", [r["days"] for r in fails])

    if passes:
        cons = [r["consistency_days_added"] for r in passes]
        print(f"\n  --- Consistency resolution (pass runs only) ---")
        print_stats("Extra days waiting", cons)
        needed = sum(1 for c in cons if c > 0)
        print(f"  Runs needing extra days: {needed:,} / {len(passes):,}  ({needed/len(passes):.1%})")

    print(f"\n  --- Cost to get funded ---")
    print(f"  Expected attempts:   {exp_attempts:.1f}")
    print(f"  Expected total cost: ${exp_cost:,.2f}")
    print(f"  Breakeven pass rate: {ACCOUNT_COST/EVAL_TARGET:.2%}")
    print()


if __name__ == "__main__":
    main()
