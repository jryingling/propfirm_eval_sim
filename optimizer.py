#!/usr/bin/env python3
"""Grid search over (rr, risk_pct, trades_per_day) for eval phase — Pareto frontier."""

from itertools import product

from eval_sim import simulate, ACCOUNT_COST, EVAL_TARGET

# Search grid
RR_VALUES       = [1.0, 1.5, 2.0, 2.5, 3.0, 4.0, 5.0]
RISK_PCT_VALUES = [0.1, 0.2, 0.3, 0.4, 0.5]
TRADES_PER_DAY  = [3, 5, 10]

EDGE = 0.01
SIMS = 3_000


def run_grid() -> list[dict]:
    combos = list(product(RR_VALUES, RISK_PCT_VALUES, TRADES_PER_DAY))
    rows   = []

    for i, (rr, risk_pct, tpd) in enumerate(combos, 1):
        print(f"\r  Running {i}/{len(combos)}...", end="", flush=True)

        results, win_rate, _ = simulate(
            rr             = rr,
            risk_pct       = risk_pct,
            edge           = EDGE,
            num_sims       = SIMS,
            trades_per_day = tpd,
        )

        passes    = [r for r in results if r["passed"]]
        fails     = [r for r in results if not r["passed"]]
        pass_rate = len(passes) / SIMS

        if pass_rate == 0:
            continue

        avg_pass_days = sum(r["days"] for r in passes) / len(passes) if passes else 0
        avg_fail_days = sum(r["days"] for r in fails)  / len(fails)  if fails  else 0

        exp_days = avg_fail_days * ((1 - pass_rate) / pass_rate) + avg_pass_days
        exp_cost = ACCOUNT_COST / pass_rate

        rows.append({
            "rr":        rr,
            "risk_pct":  risk_pct,
            "tpd":       tpd,
            "win_rate":  win_rate,
            "pass_rate": pass_rate,
            "exp_cost":  exp_cost,
            "exp_days":  exp_days,
        })

    print()
    return rows


def pareto_front(rows: list[dict]) -> list[dict]:
    """Return only non-dominated rows (lower cost AND lower days = better)."""
    front = []
    for candidate in rows:
        dominated = any(
            r["exp_cost"] <= candidate["exp_cost"] and
            r["exp_days"] <= candidate["exp_days"] and
            (r["exp_cost"] < candidate["exp_cost"] or r["exp_days"] < candidate["exp_days"])
            for r in rows
        )
        if not dominated:
            front.append(candidate)
    return sorted(front, key=lambda r: r["exp_cost"])


def main():
    print(f"Grid search: {len(RR_VALUES)} RR × {len(RISK_PCT_VALUES)} risk × "
          f"{len(TRADES_PER_DAY)} tpd = "
          f"{len(RR_VALUES)*len(RISK_PCT_VALUES)*len(TRADES_PER_DAY)} combos "
          f"× {SIMS:,} sims each")
    print(f"Edge: {EDGE:.1%}  |  Account cost: ${ACCOUNT_COST}  |  Target: ${EVAL_TARGET:,}\n")

    rows  = run_grid()
    front = pareto_front(rows)

    print(f"Pareto front — {len(front)} non-dominated combos "
          f"(sorted cheapest → fastest):\n")

    header = f"  {'RR':>4}  {'Risk%':>6}  {'TPD':>4}  {'WR':>6}  {'Pass%':>6}  {'ExpCost':>9}  {'ExpDays':>8}"
    print(header)
    print("  " + "-" * (len(header) - 2))

    for r in front:
        print(
            f"  {r['rr']:>4.1f}  "
            f"{r['risk_pct']:>5.0%}  "
            f"{r['tpd']:>4}  "
            f"{r['win_rate']:>6.2%}  "
            f"{r['pass_rate']:>6.2%}  "
            f"${r['exp_cost']:>8,.2f}  "
            f"{r['exp_days']:>8.1f}"
        )

    print(f"\n  Total valid combos: {len(rows)}")


if __name__ == "__main__":
    main()
