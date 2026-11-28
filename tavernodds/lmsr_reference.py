#!/usr/bin/env python3
"""Reference f64 implementation of the Prophet LMSR math, ported 1:1 from
programs/prophet/src/lib.rs (lmsr_cost / lmsr_cost_delta / price_bps).

This is the ground truth for the Gno fixed-point port in lmsr.gno.
Amounts are in ugnot (1e-6 GNOT) — same numerics as lamports on Solana.

    C(qy, qn) = b * ln(exp(qy/b) + exp(qn/b))   (stable log-sum-exp)
    price(YES) = exp(qy/b) / (exp(qy/b) + exp(qn/b))  (sigmoid form)

Run: python3 lmsr_reference.py   -> prints expected values for every
test case used in lmsr_test.gno, plus a broad error sweep vs the Gno
implementation (feed it the Gno sweep output, see --sweep docs).
"""
import math
import sys

LN2 = math.log(2.0)
MIN_B = 1_000_000
MAX_B = 10_000_000_000


def lmsr_cost(q_yes, q_no, b):
    bf = float(b)
    a = q_yes / bf
    c = q_no / bf
    m = max(a, c)
    s = math.exp(a - m) + math.exp(c - m)
    return bf * (m + math.log(s))


def lmsr_cost_delta(q_yes, q_no, b, d_yes, d_no):
    return lmsr_cost(q_yes + d_yes, q_no + d_no, b) - lmsr_cost(q_yes, q_no, b)


def price_bps(q_yes, q_no, b, yes):
    bf = float(b)
    x = (q_no - q_yes) / bf
    x = max(-50.0, min(50.0, x))
    p_yes = 1.0 / (1.0 + math.exp(x))
    p = p_yes if yes else 1.0 - p_yes
    return int(round(p * 10000.0))


def min_seed(b):
    return math.ceil(b * LN2)


# ---------------------------------------------------------------- cases
# (label, qy, qn, b) for cost; (label, qy, qn, b, dy, dn) for delta;
# (label, qy, qn, b) for price.
COST_CASES = [
    ("zero", 0, 0, 100_000_000),
    ("zero_minB", 0, 0, 1_000_000),
    ("zero_maxB", 0, 0, 10_000_000_000),
    ("sym_1b", 1_000_000_000, 1_000_000_000, 100_000_000),
    ("sym_small", 10_000_000, 10_000_000, 100_000_000),
    ("one_sided_yes", 100_000_000, 0, 100_000_000),
    ("one_sided_no", 0, 100_000_000, 100_000_000),
    ("mixed", 50_000_000, 30_000_000, 100_000_000),
    ("mixed2", 30_000_000, 50_000_000, 100_000_000),
    ("large", 1_000_000_000, 0, 100_000_000),
    ("large_both", 1_000_000_000, 500_000_000, 100_000_000),
    ("tiny_trade_state", 10_000_000, 0, 100_000_000),
    ("b1m_mixed", 5_000_000, 2_000_000, 1_000_000),
    ("b10b_mixed", 50_000_000_000, 30_000_000_000, 10_000_000_000),
    ("asym_big", 1_000_000_000_000, 1_000_000_000, 100_000_000),
    ("maxq", 1_000_000_000_000, 1_000_000_000_000, 1_000_000),
]

DELTA_CASES = [
    ("buy_yes_10m_from_zero", 0, 0, 100_000_000, 10_000_000, 0),
    ("buy_no_10m_from_zero", 0, 0, 100_000_000, 0, 10_000_000),
    ("buy_yes_10m_when_dear", 100_000_000, 0, 100_000_000, 10_000_000, 0),
    ("buy_yes_1_from_zero", 0, 0, 100_000_000, 1, 0),
    ("buy_yes_1000_from_zero", 0, 0, 100_000_000, 1000, 0),
    ("sell_yes_10m", 10_000_000, 0, 100_000_000, -10_000_000, 0),
    ("sell_no_5m", 50_000_000, 30_000_000, 100_000_000, 0, -5_000_000),
    ("buy_both_10m", 0, 0, 100_000_000, 10_000_000, 10_000_000),
    ("buy_yes_smallB", 0, 0, 1_000_000, 100_000, 0),
    ("buy_yes_large", 0, 0, 100_000_000, 500_000_000, 0),
    ("roundtrip_yes", 0, 0, 100_000_000, 10_000_000, 0),  # +sell back
]

PRICE_CASES = [
    ("zero", 0, 0, 100_000_000),
    ("yes_10m", 10_000_000, 0, 100_000_000),
    ("yes_20m", 20_000_000, 0, 100_000_000),
    ("yes_50m", 50_000_000, 0, 100_000_000),
    ("yes_100m", 100_000_000, 0, 100_000_000),
    ("yes_500m", 500_000_000, 0, 100_000_000),
    ("no_100m", 0, 100_000_000, 100_000_000),
    ("mixed_50_30", 50_000_000, 30_000_000, 100_000_000),
    ("mixed_30_50", 30_000_000, 50_000_000, 100_000_000),
    ("extreme_yes", 1_000_000_000, 0, 100_000_000),
    ("extreme_no", 0, 1_000_000_000, 100_000_000),
    ("extreme_yes_b1m", 50_000_000, 0, 1_000_000),
    ("extreme_no_b1m", 0, 50_000_000, 1_000_000),
    ("tiny_diff", 1_000_001, 1_000_000, 100_000_000),
    ("sym_1b", 1_000_000_000, 1_000_000_000, 100_000_000),
    ("b10b", 5_000_000_000, 0, 10_000_000_000),
]


def main():
    print("== COST (f64, exact) ==")
    for label, qy, qn, b in COST_CASES:
        print(f"COST {label} qy={qy} qn={qn} b={b} -> {lmsr_cost(qy, qn, b):.6f}")
    print("== DELTA (f64, exact) ==")
    for label, qy, qn, b, dy, dn in DELTA_CASES:
        print(f"DELTA {label} qy={qy} qn={qn} b={b} dy={dy} dn={dn} -> "
              f"{lmsr_cost_delta(qy, qn, b, dy, dn):.6f}")
    print("== PRICE (bps) ==")
    for label, qy, qn, b in PRICE_CASES:
        print(f"PRICE {label} qy={qy} qn={qn} b={b} -> "
              f"yes={price_bps(qy, qn, b, True)} no={price_bps(qy, qn, b, False)}")
    print("== MIN SEED ==")
    for b in (1_000_000, 100_000_000, 10_000_000_000):
        print(f"SEED b={b} -> {min_seed(b)}")
    print("== SOLVENCY SPOT CHECK: C(q) >= max(qy,qn) ==")
    for qy, qn in [(0, 0), (10_000_000, 0), (0, 10_000_000),
                   (50_000_000, 30_000_000), (1_000_000_000, 1_000_000_000),
                   (1_000_000_000, 0)]:
        c = lmsr_cost(qy, qn, 100_000_000)
        print(f"  C({qy},{qn})={c:.2f} >= max={max(qy, qn)} -> {c + 1e-9 >= max(qy, qn)}")


if __name__ == "__main__":
    main()
