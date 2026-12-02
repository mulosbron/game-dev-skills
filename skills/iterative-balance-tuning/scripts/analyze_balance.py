#!/usr/bin/env python3
"""Universal game balance CSV analyzer (PvP round-robin, PvE clear rates, continuous metrics).

Modes:
  --mode pvp     Pools P1 and P2 non-mirror games from a round-robin CSV to eliminate
                 first-player/side bias; reports binomial SE, z-score, SD, spread, and
                 optional NxN matchup matrix.
  --mode pve     Analyzes binary success/clear rates per entity (stage, boss, build, class)
                 against a target rate and band with binomial SE & z-scores.
  --mode metric  Analyzes continuous metrics (TTK, score, run duration, net gold) from
                 either raw per-run rows (entity, value) or pre-aggregated rows
                 (entity, n, mean, sd) with sample SE & z-scores.

Examples:
  python scripts/analyze_balance.py sim.csv --mode pvp --band 49.5 50.5 --matrix
  python scripts/analyze_balance.py pve.csv --mode pve --target 70 --band 65 75
  python scripts/analyze_balance.py ttk.csv --mode metric --value-col ttk --target 15.0 --band 13.0 17.0
"""
from __future__ import annotations

import argparse
import csv
import math
import sys
from collections import defaultdict


def analyze_pvp(args: argparse.Namespace) -> int:
    wins = defaultdict(int)
    losses = defaultdict(int)
    pair_w = defaultdict(lambda: defaultdict(int))
    pair_t = defaultdict(lambda: defaultdict(int))
    p1_tot = p2_tot = 0
    turns_sum = 0.0
    m_tot = 0

    with open(args.csv_path, encoding="utf-8-sig") as f:
        for r in csv.DictReader(f):
            cfg = r.get("config", "")
            if "_vs_" not in cfg:
                continue
            e1, e2 = cfg.split("_vs_", 1)
            m = int(r["matches"])
            w1 = round(float(r["p1_win"]) * m)
            w2 = round(float(r["p2_win"]) * m)
            p1_tot += w1
            p2_tot += w2
            if "avg_turns" in r and r["avg_turns"] != "":
                turns_sum += float(r["avg_turns"]) * m
            m_tot += m
            if e1 != e2:
                wins[e1] += w1
                losses[e1] += w2
                wins[e2] += w2
                losses[e2] += w1
                pair_w[e1][e2] += w1
                pair_t[e1][e2] += w1 + w2
                pair_w[e2][e1] += w2
                pair_t[e2][e1] += w1 + w2

    if not wins:
        print("ERROR: No valid A_vs_B non-mirror rows found.", file=sys.stderr)
        return 2

    lo, hi = args.band
    elems = sorted(wins.keys(), key=lambda e: wins[e] / max(wins[e] + losses[e], 1), reverse=True)
    n_per = wins[elems[0]] + losses[elems[0]]
    se = 50.0 / math.sqrt(max(n_per, 1))

    print(f"File: {args.csv_path}  [PvP] (N={n_per} non-mirror/entity, binomial SE=+/-{se:.2f}%)")
    wrs = []
    in_band = 0
    for e in elems:
        w_n, l_n = wins[e], losses[e]
        wr = 100.0 * w_n / max(w_n + l_n, 1)
        wrs.append(wr)
        ok = lo <= wr <= hi
        if ok:
            in_band += 1
        z = (wr - 50.0) / se if se > 0 else 0.0
        sig = "noise" if abs(z) < 1.5 else f"{z:+.1f}sigma"
        tag = "OK" if ok else ("HIGH" if wr > hi else "LOW")
        print(f"  {e:16s} {wr:6.2f}%  {w_n:5d}-{l_n:5d}  {tag:4s}  ({sig})")

    mean = sum(wrs) / len(wrs)
    sd = math.sqrt(sum((x - mean) ** 2 for x in wrs) / len(wrs))
    extra = f" | AvgTurns={turns_sum/max(m_tot,1):.1f}" if turns_sum > 0 else ""
    print(
        f"In {lo}-{hi}%: {in_band}/{len(elems)} | SD={sd:.2f}% | Spread={max(wrs)-min(wrs):.2f} "
        f"| P1={100*p1_tot/max(p1_tot+p2_tot,1):.2f}%{extra}"
    )

    if args.matrix:
        print("\nMatchup Matrix (row win% vs col):")
        labels = [e[:4] for e in elems]
        print("| | " + " | ".join(labels) + " |")
        print("|---|" + "---|" * len(elems))
        for e1 in elems:
            cells = []
            for e2 in elems:
                if e1 == e2:
                    cells.append("—")
                else:
                    cells.append(f"{round(100 * pair_w[e1][e2] / max(pair_t[e1][e2], 1))}")
            print(f"| **{e1[:4]}** | " + " | ".join(cells) + " |")
    return 0


def analyze_pve(args: argparse.Namespace) -> int:
    lo, hi = args.band
    target = args.target if args.target is not None else 0.5 * (lo + hi)
    p0 = max(min(target / 100.0, 0.999), 0.001)

    totals = defaultdict(int)
    succs = defaultdict(int)
    with open(args.csv_path, encoding="utf-8-sig") as f:
        for r in csv.DictReader(f):
            ent = (r.get(args.entity_col) or r.get("entity") or r.get("config") or "").strip()
            if not ent:
                continue
            n = int(float(r.get("trials") or r.get("runs") or r.get("matches") or 0))
            if "successes" in r and r["successes"] != "":
                s = round(float(r["successes"]))
            elif "clears" in r and r["clears"] != "":
                s = round(float(r["clears"]))
            elif "clear_rate" in r and r["clear_rate"] != "":
                rate = float(r["clear_rate"])
                s = round((rate / 100.0 if rate > 1.0 else rate) * n)
            else:
                continue
            totals[ent] += n
            succs[ent] += s

    if not totals:
        print("ERROR: No valid PvE rows found (expected entity + trials/runs + successes/clears/clear_rate).", file=sys.stderr)
        return 2

    elems = sorted(totals.keys(), key=lambda e: succs[e] / max(totals[e], 1), reverse=True)
    print(f"File: {args.csv_path}  [PvE] (target={target:.1f}%, band={lo}-{hi}%)")
    rates = []
    in_band = 0
    for e in elems:
        n, s = totals[e], succs[e]
        rate = 100.0 * s / max(n, 1)
        rates.append(rate)
        se = 100.0 * math.sqrt(p0 * (1.0 - p0) / max(n, 1))
        z = (rate - target) / se if se > 0 else 0.0
        sig = "noise" if abs(z) < 1.5 else f"{z:+.1f}sigma"
        ok = lo <= rate <= hi
        if ok:
            in_band += 1
        tag = "OK" if ok else ("HIGH" if rate > hi else "LOW")
        print(f"  {e:16s} {rate:6.2f}%  ({s:5d}/{n:5d})  SE=+/-{se:.2f}%  {tag:4s}  ({sig})")

    mean = sum(rates) / len(rates)
    sd = math.sqrt(sum((x - mean) ** 2 for x in rates) / len(rates))
    print(f"In {lo}-{hi}%: {in_band}/{len(elems)} | Mean={mean:.2f}% | SD={sd:.2f}% | Spread={max(rates)-min(rates):.2f}")
    return 0


def analyze_metric(args: argparse.Namespace) -> int:
    lo, hi = args.band
    target = args.target if args.target is not None else 0.5 * (lo + hi)
    raw: dict[str, list[float]] = defaultdict(list)
    agg: dict[str, tuple[int, float, float]] = {}

    with open(args.csv_path, encoding="utf-8-sig") as f:
        reader = csv.DictReader(f)
        fields = set(reader.fieldnames or [])
        for r in reader:
            ent = (r.get(args.entity_col) or r.get("entity") or r.get("config") or "").strip()
            if not ent:
                continue
            if {"n", "mean", "sd"}.issubset(fields) and r.get("mean", "") != "":
                agg[ent] = (int(float(r["n"])), float(r["mean"]), float(r["sd"]))
            elif args.value_col in r and r[args.value_col] != "":
                raw[ent].append(float(r[args.value_col]))

    stats: dict[str, tuple[int, float, float]] = dict(agg)
    for ent, vals in raw.items():
        n = len(vals)
        mean = sum(vals) / n
        sd = math.sqrt(sum((x - mean) ** 2 for x in vals) / max(n - 1, 1)) if n > 1 else 0.0
        stats[ent] = (n, mean, sd)

    if not stats:
        print(f"ERROR: No valid metric rows found (expected '{args.value_col}' or n,mean,sd).", file=sys.stderr)
        return 2

    elems = sorted(stats.keys(), key=lambda e: stats[e][1], reverse=True)
    print(f"File: {args.csv_path}  [Metric: {args.value_col}] (target={target:.2f}, band={lo}-{hi})")
    means = []
    in_band = 0
    for e in elems:
        n, mean, sd = stats[e]
        means.append(mean)
        se = sd / math.sqrt(max(n, 1)) if sd > 0 else 0.0
        z = (mean - target) / se if se > 0 else 0.0
        sig = "n/a" if se == 0 else ("noise" if abs(z) < 1.5 else f"{z:+.1f}sigma")
        ok = lo <= mean <= hi
        if ok:
            in_band += 1
        tag = "OK" if ok else ("HIGH" if mean > hi else "LOW")
        print(f"  {e:16s} mean={mean:8.2f}  sd={sd:6.2f}  SE=+/-{se:5.2f} (N={n:5d})  {tag:4s}  ({sig})")

    g_mean = sum(means) / len(means)
    g_sd = math.sqrt(sum((x - g_mean) ** 2 for x in means) / len(means))
    print(f"In {lo}-{hi}: {in_band}/{len(elems)} | FieldMean={g_mean:.2f} | FieldSD={g_sd:.2f} | Spread={max(means)-min(means):.2f}")
    return 0


def main() -> int:
    ap = argparse.ArgumentParser(description="Analyze PvP, PvE, or continuous game balance CSVs.")
    ap.add_argument("csv_path", help="Path to balance CSV")
    ap.add_argument("--mode", choices=["pvp", "pve", "metric"], default="pvp")
    ap.add_argument("--entity-col", default="entity", help="Entity column name (pve/metric modes)")
    ap.add_argument("--value-col", default="value", help="Value column name (metric mode)")
    ap.add_argument("--target", type=float, default=None, help="Target value (default: midpoint of --band)")
    ap.add_argument("--band", type=float, nargs=2, default=[48.0, 52.0], metavar=("LO", "HI"))
    ap.add_argument("--matrix", action="store_true", help="Print NxN matchup winrate matrix (pvp mode)")
    args = ap.parse_args()

    if args.mode == "pvp":
        return analyze_pvp(args)
    if args.mode == "pve":
        return analyze_pve(args)
    return analyze_metric(args)


if __name__ == "__main__":
    raise SystemExit(main())
