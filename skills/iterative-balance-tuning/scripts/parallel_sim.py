#!/usr/bin/env python3
"""High-throughput parallel simulation runner for any headless game simulator.

Streams stdout in memory (avoiding GB-scale log files on disk), enforces exact
integer-percent divisor safety (100 % matches_per_shard == 0) when parsing
integer percentages, writes atomic progress.json for live ETA monitoring, and
merges all shards into a single CSV + summary.

Presets:
  --preset pvp  Parses lines like:
                  [sim] A_vs_B P1:52% P2:48% draw:0% timeout:0% turns:12.4
                (Optional trailing key:val tokens like deckout:4% are captured if present.)
  --preset kv   Parses generic key=value summary lines for PvE / economy / custom sims:
                  [sim] warrior_stage3 trials=25 successes=18 avg_ttk=14.2 avg_gold=340

Examples:
  python scripts/parallel_sim.py \
    --cmd 'godot --headless res://Sim.tscn -- --matches={matches} --seed={seed}' \
    --preset pvp --prefix '[sim]' --matchups 121 --shards 40 --matches-per-shard 25 \
    --workers 16 --out sim_merged.csv --band 49.5 50.5

  python scripts/parallel_sim.py \
    --cmd 'python my_pve_sim.py --runs {matches} --seed {seed}' \
    --preset kv --prefix '[pve]' --matchups 6 --shards 20 --matches-per-shard 50 \
    --workers 8 --out pve_merged.csv --allow-any-divisor
"""
from __future__ import annotations

import argparse
import concurrent.futures
import csv
import json
import math
import re
import shlex
import subprocess
import sys
import threading
import time
from collections import defaultdict
from datetime import datetime
from pathlib import Path

PVP_RE_TEMPLATE = (
    r"^{prefix}\s+(\S+)\s+P1:(\d+)%\s+P2:(\d+)%\s+"
    r"draw:(\d+)%\s+timeout:(\d+)%\s+(?:turns|duration):([\d.]+)"
    r"(?:\s+\w+:(\d+)%)?"
)
KV_TOKEN_RE = re.compile(r"([A-Za-z_][A-Za-z0-9_]*)=([-+]?\d+(?:\.\d+)?)(%?)")


def parse_args() -> argparse.Namespace:
    ap = argparse.ArgumentParser(description="Run sharded headless game simulations in parallel.")
    ap.add_argument("--cmd", required=True, help="Command template containing {matches} and {seed}")
    ap.add_argument("--preset", choices=["pvp", "kv"], default="pvp", help="Stdout summary line format")
    ap.add_argument("--prefix", default="[sim]", help="Summary line prefix to capture")
    ap.add_argument("--matchups", type=int, default=121, help="Expected summary lines per shard")
    ap.add_argument("--shards", type=int, default=40, help="Number of shards to run")
    ap.add_argument("--matches-per-shard", type=int, default=25, help="Runs/matches per item per shard")
    ap.add_argument("--allow-any-divisor", action="store_true", help="Skip 100 %% matches_per_shard == 0 check (only safe if simulator does not print integer %%)")
    ap.add_argument("--workers", type=int, default=16, help="Max concurrent simulator processes")
    ap.add_argument("--base-seed", type=int, default=42, help="Starting seed")
    ap.add_argument("--seed-stride", type=int, default=0, help="Seed stride per shard (default: matches-per-shard)")
    ap.add_argument("--out", default="", help="Output merged CSV path")
    ap.add_argument("--progress", default="progress.json", help="Path for atomic live progress JSON")
    ap.add_argument("--band", type=float, nargs=2, default=[49.5, 50.5], metavar=("LO", "HI"), help="Target winrate band (pvp summary)")
    return ap.parse_args()


def main() -> int:
    args = parse_args()
    mps = args.matches_per_shard
    if args.preset == "pvp" and not args.allow_any_divisor and 100 % mps != 0:
        print(
            f"ERROR: --matches-per-shard={mps} does not divide 100 evenly "
            f"(use 10, 20, 25, 50, or 100 to prevent integer-percent rounding drift).",
            file=sys.stderr,
        )
        return 2

    stride = args.seed_stride if args.seed_stride > 0 else mps
    pvp_re = re.compile(PVP_RE_TEMPLATE.format(prefix=re.escape(args.prefix)))
    progress_path = Path(args.progress)
    total_items = args.matchups * args.shards
    total_runs = total_items * mps

    t0 = time.time()
    print(
        f"Launching {args.shards} shards x {mps} runs (preset={args.preset}, workers={args.workers}) "
        f"= {total_runs:,} total runs (base_seed={args.base_seed}, stride={stride})..."
    )

    lock = threading.Lock()
    done_items = 0
    done_shards = 0

    def write_progress() -> None:
        elapsed = time.time() - t0
        pct = 100.0 * done_items / max(total_items, 1)
        rate = done_items / elapsed if elapsed > 1.0 else 0.0
        eta_s = (total_items - done_items) / rate if rate > 0 else -1.0
        payload = {
            "done_items": done_items,
            "total_items": total_items,
            "done_runs": done_items * mps,
            "total_runs": total_runs,
            "done_shards": done_shards,
            "total_shards": args.shards,
            "pct": round(pct, 2),
            "elapsed_s": round(elapsed, 1),
            "eta_s": round(eta_s, 1),
        }
        tmp = progress_path.with_suffix(".tmp")
        tmp.write_text(json.dumps(payload), encoding="utf-8")
        try:
            tmp.replace(progress_path)
        except OSError:
            pass

    write_progress()

    def run_shard(k: int):
        nonlocal done_items, done_shards
        seed = args.base_seed + k * stride
        cmd_str = args.cmd.format(matches=mps, seed=seed)
        cmd = shlex.split(cmd_str, posix=False)
        proc = subprocess.Popen(
            cmd,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            bufsize=1,
            text=True,
            encoding="utf-8",
            errors="replace",
        )
        rows = {}
        assert proc.stdout is not None
        for line in proc.stdout:
            if not line.startswith(args.prefix):
                continue
            stripped = line.strip()
            if args.preset == "pvp":
                m = pvp_re.match(stripped)
                if m:
                    rows[m.group(1)] = (
                        int(m.group(2)),
                        int(m.group(3)),
                        int(m.group(4)),
                        int(m.group(5)),
                        float(m.group(6)),
                        int(m.group(7)) if m.group(7) is not None else 0,
                    )
                    with lock:
                        done_items += 1
                        if done_items % 10 == 0 or done_items == total_items:
                            write_progress()
            else:
                rest = stripped[len(args.prefix):].strip()
                parts = rest.split(None, 1)
                if len(parts) == 2:
                    entity, kv_str = parts
                    parsed = {}
                    for km in KV_TOKEN_RE.finditer(kv_str):
                        key, val_s, is_pct = km.group(1), km.group(2), km.group(3)
                        parsed[key] = (float(val_s), bool(is_pct))
                    if parsed:
                        rows[entity] = parsed
                        with lock:
                            done_items += 1
                            if done_items % 10 == 0 or done_items == total_items:
                                write_progress()
        rc = proc.wait()
        with lock:
            done_shards += 1
            write_progress()
        return k, seed, rc, rows

    shards_ok = 0
    stamp = datetime.now().strftime("%Y-%m-%dT%H-%M-%S")
    out_path = Path(args.out) if args.out else Path(f"sim_merged_{total_runs}_{stamp}.csv")
    out_path.parent.mkdir(parents=True, exist_ok=True)

    if args.preset == "pvp":
        agg = defaultdict(lambda: {"m": 0, "p1": 0, "p2": 0, "draw": 0, "timeout": 0, "turns_sum": 0.0, "extra": 0})
        with concurrent.futures.ThreadPoolExecutor(max_workers=args.workers) as ex:
            for k, seed, rc, rows in ex.map(run_shard, range(args.shards)):
                if rc not in (0, 139, 3221225477):
                    print(f"  WARNING: shard {k} (seed={seed}) exited with code {rc}", file=sys.stderr)
                if len(rows) == args.matchups:
                    shards_ok += 1
                else:
                    print(f"  WARNING: shard {k} produced {len(rows)}/{args.matchups} items!", file=sys.stderr)
                for cfg, (p1_pct, p2_pct, dr_pct, to_pct, turns, ex_pct) in rows.items():
                    a = agg[cfg]
                    a["m"] += mps
                    a["p1"] += round(p1_pct * mps / 100.0)
                    a["p2"] += round(p2_pct * mps / 100.0)
                    a["draw"] += round(dr_pct * mps / 100.0)
                    a["timeout"] += round(to_pct * mps / 100.0)
                    a["turns_sum"] += turns * mps
                    a["extra"] += round(ex_pct * mps / 100.0)

        if shards_ok != args.shards:
            print(f"ERROR: Only {shards_ok}/{args.shards} shards completed cleanly.", file=sys.stderr)
            return 1

        with out_path.open("w", encoding="utf-8", newline="") as f:
            w = csv.writer(f)
            w.writerow(["suite", "config", "matches", "p1_win", "p2_win", "draw", "timeout", "avg_turns", "extra_rate"])
            for cfg, a in agg.items():
                n = a["m"]
                w.writerow([
                    args.prefix.strip("[]"), cfg, n,
                    f"{a['p1']/n:.4f}", f"{a['p2']/n:.4f}", f"{a['draw']/n:.4f}",
                    f"{a['timeout']/n:.4f}", f"{a['turns_sum']/n:.1f}", f"{a['extra']/n:.4f}",
                ])

        elapsed = time.time() - t0
        print(f"DONE in {elapsed:.1f}s ({elapsed/60:.1f}m) -> {out_path}")

        wins = defaultdict(int)
        losses = defaultdict(int)
        p1_tot = p2_tot = 0
        turns_tot = 0.0
        m_tot = 0
        for cfg, a in agg.items():
            if "_vs_" not in cfg:
                continue
            e1, e2 = cfg.split("_vs_", 1)
            p1_tot += a["p1"]
            p2_tot += a["p2"]
            turns_tot += a["turns_sum"]
            m_tot += a["m"]
            if e1 != e2:
                wins[e1] += a["p1"]
                losses[e1] += a["p2"]
                wins[e2] += a["p2"]
                losses[e2] += a["p1"]

        lo, hi = args.band
        elems = sorted(wins.keys(), key=lambda e: wins[e] / max(wins[e] + losses[e], 1), reverse=True)
        wrs = []
        in_band = 0
        for e in elems:
            w_n, l_n = wins[e], losses[e]
            wr = 100.0 * w_n / max(w_n + l_n, 1)
            wrs.append(wr)
            ok = lo <= wr <= hi
            if ok:
                in_band += 1
            tag = f"OK({lo}-{hi})" if ok else ("HIGH" if wr > hi else "LOW")
            print(f"  {e:16s} {wr:6.2f}%  {w_n:5d}-{l_n:5d}  {tag}")

        if wrs:
            mean = sum(wrs) / len(wrs)
            sd = math.sqrt(sum((x - mean) ** 2 for x in wrs) / len(wrs))
            n_per = wins[elems[0]] + losses[elems[0]]
            se = 50.0 / math.sqrt(max(n_per, 1))
            print(
                f"In {lo}-{hi}%: {in_band}/{len(elems)} | SD={sd:.2f}% | Spread={max(wrs)-min(wrs):.2f} "
                f"| SE=+/-{se:.2f}% (N={n_per}) | P1={100*p1_tot/max(p1_tot+p2_tot,1):.2f}% | AvgTurns={turns_tot/max(m_tot,1):.1f}"
            )
        return 0

    # Generic key=value preset (PvE / economy / custom telemetry)
    kv_agg: dict[str, dict[str, list[float]]] = defaultdict(lambda: defaultdict(list))
    all_keys: list[str] = []
    seen_keys: set[str] = set()
    with concurrent.futures.ThreadPoolExecutor(max_workers=args.workers) as ex:
        for k, seed, rc, rows in ex.map(run_shard, range(args.shards)):
            if rc != 0:
                print(f"  WARNING: shard {k} (seed={seed}) exited with code {rc}", file=sys.stderr)
            if len(rows) == args.matchups:
                shards_ok += 1
            else:
                print(f"  WARNING: shard {k} produced {len(rows)}/{args.matchups} items!", file=sys.stderr)
            for entity, metrics in rows.items():
                for key, (val, _is_pct) in metrics.items():
                    if key not in seen_keys:
                        seen_keys.add(key)
                        all_keys.append(key)
                    kv_agg[entity][key].append(val)

    if shards_ok != args.shards:
        print(f"ERROR: Only {shards_ok}/{args.shards} shards completed cleanly.", file=sys.stderr)
        return 1

    with out_path.open("w", encoding="utf-8", newline="") as f:
        w = csv.writer(f)
        w.writerow(["entity", "shards", "runs"] + all_keys)
        for entity in sorted(kv_agg.keys()):
            row = [entity, args.shards, args.shards * mps]
            for key in all_keys:
                vals = kv_agg[entity].get(key, [])
                if not vals:
                    row.append("")
                elif key in ("trials", "successes", "wins", "losses", "deaths", "clears", "matches"):
                    row.append(str(round(sum(vals))))
                else:
                    row.append(f"{sum(vals)/len(vals):.4f}")
            w.writerow(row)

    elapsed = time.time() - t0
    print(f"DONE in {elapsed:.1f}s ({elapsed/60:.1f}m) -> {out_path} ({len(kv_agg)} entities)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
