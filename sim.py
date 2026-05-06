#!/usr/bin/env python3
"""Prop firm evaluation challenge simulator."""

import argparse
import numpy as np

# Hardcoded prop firm parameters
BALANCE      = 50_000
MAX_DD       = 2_000
EVAL_TARGET  = 3_000
ACCOUNT_COST = 125.6


def calc_win_rate(rr: float, edge: float) -> float:
    """Derive win rate from RR and edge.

    edge = WR * RR - (1 - WR)  =>  WR = (1 + edge) / (1 + RR)
    """
    return (1 + edge) / (1 + rr)


def simulate(
    rr: float,
    risk_pct: float,
    edge: float = 0.01,
    num_sims: int = 10_000,
) -> tuple:
    """
    Simulate prop firm evaluations, terminating each run when a wall is hit.

    Returns
    -------
    passed       : list[bool]
    trades_taken : list[int]  — trades until pass or bust
    win_rate     : float
    risk_per_trade : float
    """
    win_rate         = calc_win_rate(rr, edge)
    risk_per_trade   = risk_pct * MAX_DD
    reward_per_trade = risk_per_trade * rr

    rng = np.random.default_rng()

    passed       = []
    trades_taken = []

    for _ in range(num_sims):
        equity = 0.0
        peak   = 0.0
        trades = 0

        while True:
            trades += 1
            if rng.random() < win_rate:
                equity += reward_per_trade
            else:
                equity -= risk_per_trade

            peak     = max(peak, equity)
            drawdown = peak - equity

            if equity >= EVAL_TARGET:
                passed.append(True)
                break
            if drawdown >= MAX_DD:
                passed.append(False)
                break

        trades_taken.append(trades)

    return passed, trades_taken, win_rate, risk_per_trade


def print_trade_stats(label: str, counts: list[int]) -> None:
    if not counts:
        print(f"  {label}: n/a")
        return
    arr = np.array(counts)
    print(f"  {label} trades  (n={len(arr):,}):  "
          f"min={arr.min()}  median={int(np.median(arr))}  "
          f"avg={arr.mean():.1f}  max={arr.max()}")


def main():
    parser = argparse.ArgumentParser(
        description="Prop firm evaluation challenge simulator "
                    f"(${BALANCE:,} account | ${MAX_DD:,} max DD | ${EVAL_TARGET:,} target)"
    )
    parser.add_argument("--rr",       type=float, required=True,
                        help="Reward-to-risk ratio, e.g. 1.5")
    parser.add_argument("--risk-pct", type=float, required=True,
                        help="Fraction of max drawdown to risk per trade, e.g. 0.5")
    parser.add_argument("--edge",     type=float, default=0.01,
                        help="Trader edge (default: 0.01 = 1%%); win rate is derived from this + RR")
    parser.add_argument("--num-sims", type=int,   default=10_000,
                        help="Number of simulations (default: 10000)")
    args = parser.parse_args()

    passed, trades_taken, win_rate, risk_per_trade = simulate(
        rr=args.rr,
        risk_pct=args.risk_pct,
        edge=args.edge,
        num_sims=args.num_sims,
    )

    pass_count = sum(passed)
    pass_rate  = pass_count / args.num_sims

    pass_trades = [t for t, p in zip(trades_taken, passed) if p]
    fail_trades = [t for t, p in zip(trades_taken, passed) if not p]

    print(f"\nSimulation results ({args.num_sims:,} runs)")
    print(f"  Account balance: ${BALANCE:,}")
    print(f"  Win rate:        {win_rate:.2%}  (derived from RR + edge)")
    print(f"  Edge:            {args.edge:.1%}")
    print(f"  R:R:             {args.rr}")
    print(f"  Risk/trade:      ${risk_per_trade:,.2f}  ({args.risk_pct:.0%} of max DD)")
    print(f"  Reward/trade:    ${risk_per_trade * args.rr:,.2f}")
    print(f"  Max drawdown:    ${MAX_DD:,}")
    print(f"  Eval target:     ${EVAL_TARGET:,}")
    print(f"\n  Passed: {pass_count:,} / {args.num_sims:,}  ({pass_rate:.2%})")
    print()
    print_trade_stats("Pass", pass_trades)
    print_trade_stats("Fail", fail_trades)


if __name__ == "__main__":
    main()
