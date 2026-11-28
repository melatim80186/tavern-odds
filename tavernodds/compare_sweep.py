#!/usr/bin/env python3
"""Compare Gno sweep output (from `gno test -v`, saved to a file) against
the f64 Python reference in lmsr_reference.py. Reports max errors.
Usage: python3 compare_sweep.py gno_output.txt
"""
import math
import re
import sys

sys.path.insert(0, ".")
from lmsr_reference import lmsr_cost, lmsr_cost_delta, price_bps, min_seed

COST = re.compile(r"COST qy=(-?\d+) qn=(-?\d+) b=(-?\d+) -> (-?\d+)")
SWC = re.compile(r"SWEEP_COST qy=(-?\d+) qn=(-?\d+) b=(-?\d+) -> (-?\d+)")
DELTA = re.compile(r"DELTA qy=(-?\d+) qn=(-?\d+) b=(-?\d+) dy=(-?\d+) dn=(-?\d+) -> (-?\d+)")
SWD = re.compile(r"SWEEP_DELTA qy=(-?\d+) qn=(-?\d+) b=(-?\d+) dy=(-?\d+) dn=(-?\d+) -> (-?\d+)")
SWS = re.compile(r"SWEEP_SELL qy=(-?\d+) qn=(-?\d+) b=(-?\d+) dy=(-?\d+) dn=(-?\d+) -> (-?\d+)")
PRICE = re.compile(r"PRICE qy=(-?\d+) qn=(-?\d+) b=(-?\d+) -> yes=(-?\d+) no=(-?\d+)")
SWP = re.compile(r"SWEEP_PRICE qy=(-?\d+) qn=(-?\d+) b=(-?\d+) -> yes=(-?\d+)")
SEED = re.compile(r"SEED b=(-?\d+) -> (-?\d+)")


def main():
    path = sys.argv[1]
    worst_cost = (0.0, None)       # (abs err, label)
    worst_cost_rel_b = (0.0, None)  # err / b
    worst_delta = (0.0, None)
    worst_price = (0, None)
    worst_seed = (0, None)
    n_cost = n_delta = n_price = 0
    cost_over_tol = []
    delta_over_tol = []
    price_over_tol = []
    for line in open(path):
        m = COST.match(line.strip()) or SWC.match(line.strip())
        if m:
            qy, qn, b, g = map(int, m.groups())
            ref = lmsr_cost(qy, qn, b)
            err = g - ref
            n_cost += 1
            if abs(err) > abs(worst_cost[0]):
                worst_cost = (err, f"qy={qy} qn={qn} b={b} gno={g} ref={ref:.3f}")
            if abs(err) / b > abs(worst_cost_rel_b[0]):
                worst_cost_rel_b = (err / b, f"qy={qy} qn={qn} b={b} err={err:.3f}")
            tol = max(10.0, b * 2e-8)
            if abs(err) > tol:
                cost_over_tol.append((err, qy, qn, b))
            continue
        m = DELTA.match(line.strip()) or SWD.match(line.strip()) or SWS.match(line.strip())
        if m:
            qy, qn, b, dy, dn, g = map(int, m.groups())
            ref = lmsr_cost_delta(qy, qn, b, dy, dn)
            err = g - ref
            n_delta += 1
            if abs(err) > abs(worst_delta[0]):
                worst_delta = (err, f"qy={qy} qn={qn} b={b} dy={dy} dn={dn} gno={g} ref={ref:.3f}")
            tol = max(10.0, b * 2e-8)
            if abs(err) > tol:
                delta_over_tol.append((err, qy, qn, b, dy, dn))
            continue
        m = PRICE.match(line.strip())
        if m:
            qy, qn, b, gy, gn = map(int, m.groups())
            ry = price_bps(qy, qn, b, True)
            rn = price_bps(qy, qn, b, False)
            n_price += 1
            for g, r, side in ((gy, ry, "yes"), (gn, rn, "no")):
                if abs(g - r) > abs(worst_price[0]):
                    worst_price = (g - r, f"qy={qy} qn={qn} b={b} {side} gno={g} ref={r}")
                if abs(g - r) > 1:
                    price_over_tol.append((g - r, qy, qn, b, side))
            continue
        m = SWP.match(line.strip())
        if m:
            qy, qn, b, gy = map(int, m.groups())
            ry = price_bps(qy, qn, b, True)
            n_price += 1
            if abs(gy - ry) > abs(worst_price[0]):
                worst_price = (gy - ry, f"qy={qy} qn={qn} b={b} yes gno={gy} ref={ry}")
            if abs(gy - ry) > 1:
                price_over_tol.append((gy - ry, qy, qn, b, "yes"))
            continue
        m = SEED.match(line.strip())
        if m:
            b, g = map(int, m.groups())
            r = min_seed(b)
            if abs(g - r) > abs(worst_seed[0]):
                worst_seed = (g - r, f"b={b} gno={g} ref={r}")
            continue

    print(f"cases: cost={n_cost} delta={n_delta} price={n_price}")
    print(f"WORST COST  err={worst_cost[0]:+.3f} ugnot  [{worst_cost[1]}]")
    print(f"WORST COST/b err={worst_cost_rel_b[0]:+.3e}  [{worst_cost_rel_b[1]}]")
    print(f"WORST DELTA err={worst_delta[0]:+.3f} ugnot  [{worst_delta[1]}]")
    print(f"WORST PRICE err={worst_price[0]:+d} bps  [{worst_price[1]}]")
    print(f"WORST SEED  err={worst_seed[0]:+d} ugnot  [{worst_seed[1]}]")
    print(f"cost over tol(max(10, b*2e-8)): {len(cost_over_tol)} {cost_over_tol[:5]}")
    print(f"delta over tol: {len(delta_over_tol)} {delta_over_tol[:5]}")
    print(f"price over 1bp: {len(price_over_tol)} {price_over_tol[:5]}")


if __name__ == "__main__":
    main()
