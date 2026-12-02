#!/usr/bin/env python3
"""Safe, genre-agnostic CSV parameter patcher with invariant guards and budget verification.

Supports arbitrary numeric columns (int or float) in any game data table:
units, weapons, skills, enemies, buildings, cards, loot weights, or economy curves.

Edit formats:
  1. Explicit multi-column:  ID:col=val,col2=val2   (e.g. WARRIOR:hp=120,atk=14)
  2. Shorthand with --cols:  ID=v1/v2               (e.g. --cols atk,hp W026=3/4)

Examples:
  # RPG / Action units with per-column bounds and weighted zero-sum check
  python scripts/patch_balance_csv.py data/units.csv --id-col id --group-col faction \
    --bounds atk:1:25,hp:10:200 --weights atk:2.0,hp:0.5 --require-zero-sum \
    KNIGHT:hp=110 MAGE:atk=14

  # Card-game shorthand with max-cap + exempt keyword guard
  python scripts/patch_balance_csv.py Resources/cards.csv --cols atk,hp \
    --bounds atk:0:5,hp:1:5 --exempt-col keywords --exempt-tag special_summon \
    --require-zero-sum W026=3/3 FS004=4/4
"""
from __future__ import annotations

import argparse
import csv
import sys
from pathlib import Path


def parse_bounds(spec: str) -> dict[str, tuple[float | None, float | None]]:
    out: dict[str, tuple[float | None, float | None]] = {}
    if not spec.strip():
        return out
    for part in spec.split(","):
        part = part.strip()
        if not part:
            continue
        col, lo_s, hi_s = part.split(":", 2)
        lo = float(lo_s) if lo_s != "" else None
        hi = float(hi_s) if hi_s != "" else None
        out[col.strip()] = (lo, hi)
    return out


def parse_weights(spec: str) -> dict[str, float]:
    out: dict[str, float] = {}
    if not spec.strip():
        return out
    for part in spec.split(","):
        part = part.strip()
        if not part:
            continue
        col, w_s = part.split(":", 1)
        out[col.strip()] = float(w_s)
    return out


def fmt_num(val: float, was_int: bool) -> str:
    if was_int and abs(val - round(val)) < 1e-9:
        return str(int(round(val)))
    return f"{val:g}"


def main() -> int:
    ap = argparse.ArgumentParser(description="Patch numeric balance columns in any CSV safely.")
    ap.add_argument("csv_path", type=Path, help="Path to balance CSV")
    ap.add_argument("edits", nargs="+", help="Edits as ID:col=val,col2=val2 or (with --cols) ID=v1/v2")
    ap.add_argument("--id-col", default="id", help="Row identifier column")
    ap.add_argument("--group-col", default="", help="Optional faction/class/category column for logging")
    ap.add_argument("--cols", default="", help="Comma-separated columns for shorthand ID=v1/v2 edits")
    ap.add_argument("--bounds", default="", help="Per-column bounds: col:min:max,col2:min:max (blank min/max allowed)")
    ap.add_argument("--exempt-col", default="", help="Optional tags/keywords column allowing values above max bound")
    ap.add_argument("--exempt-tag", default="", help="Tag substring in --exempt-col that exempts max bound")
    ap.add_argument("--weights", default="", help="Optional column weights for budget math: col:w,col2:w2 (default 1.0)")
    ap.add_argument("--require-zero-sum", action="store_true", help="Abort if |weighted net delta| > --zero-sum-tol")
    ap.add_argument("--zero-sum-tol", type=float, default=1.0, help="Allowed |weighted net delta| when --require-zero-sum is set")
    ap.add_argument("--dry-run", action="store_true", help="Validate and print plan without writing")
    args = ap.parse_args()

    shorthand_cols = [c.strip() for c in args.cols.split(",") if c.strip()]
    bounds = parse_bounds(args.bounds)
    weights = parse_weights(args.weights)

    changes: dict[str, dict[str, float]] = {}
    for item in args.edits:
        if ":" in item and "=" in item.split(":", 1)[1]:
            cid, kv_part = item.split(":", 1)
            cid = cid.strip()
            changes.setdefault(cid, {})
            for assign in kv_part.split(","):
                k, v = assign.split("=", 1)
                changes[cid][k.strip()] = float(v.strip())
        elif "=" in item and shorthand_cols:
            cid, vals_s = item.split("=", 1)
            vals = vals_s.split("/")
            if len(vals) != len(shorthand_cols):
                print(f"ERROR: '{item}' has {len(vals)} values, expected {len(shorthand_cols)} for --cols {args.cols}", file=sys.stderr)
                return 2
            cid = cid.strip()
            changes.setdefault(cid, {})
            for c, v in zip(shorthand_cols, vals):
                changes[cid][c] = float(v.strip())
        else:
            print(f"ERROR: Cannot parse edit '{item}'. Use ID:col=val or pass --cols with ID=v1/v2.", file=sys.stderr)
            return 2

    rows = []
    applied = set()
    net_delta = 0.0
    pos_delta = 0.0
    neg_delta = 0.0

    with args.csv_path.open("r", encoding="utf-8-sig", newline="") as f:
        reader = csv.reader(f)
        header = next(reader)
        col = {h.strip(): i for i, h in enumerate(header)}
        if args.id_col not in col:
            print(f"ERROR: --id-col '{args.id_col}' not found in {args.csv_path}", file=sys.stderr)
            return 2
        rows.append(header)

        for row in reader:
            cid = row[col[args.id_col]].strip() if row else ""
            if cid in changes:
                tags = row[col[args.exempt_col]].lower() if (args.exempt_col and args.exempt_col in col) else ""
                is_exempt = bool(args.exempt_tag and args.exempt_tag.lower() in tags)
                group = row[col[args.group_col]] if (args.group_col and args.group_col in col) else ""

                edit_notes = []
                row_w_delta = 0.0
                for cname, new_val in changes[cid].items():
                    if cname not in col:
                        print(f"ERROR: Column '{cname}' not found in {args.csv_path}", file=sys.stderr)
                        return 2
                    old_str = row[col[cname]].strip()
                    was_int = "." not in old_str
                    old_val = float(old_str)

                    if cname in bounds:
                        lo, hi = bounds[cname]
                        if lo is not None and new_val < lo:
                            print(f"RULE VIOLATION: {cid}.{cname}={new_val:g} < min {lo:g}", file=sys.stderr)
                            return 2
                        if hi is not None and new_val > hi and not is_exempt:
                            print(
                                f"RULE VIOLATION: {cid}.{cname}={new_val:g} > max {hi:g}"
                                + (f" without exempt tag '{args.exempt_tag}'" if args.exempt_tag else ""),
                                file=sys.stderr,
                            )
                            return 2

                    delta = new_val - old_val
                    w = weights.get(cname, 1.0)
                    row_w_delta += delta * w
                    row[col[cname]] = fmt_num(new_val, was_int)
                    edit_notes.append(f"{cname}:{old_str}->{row[col[cname]]}")

                net_delta += row_w_delta
                if row_w_delta >= 0:
                    pos_delta += row_w_delta
                else:
                    neg_delta += -row_w_delta
                print(f"  {cid:12s} {group:12s} {', '.join(edit_notes):32s} (w_delta={row_w_delta:+.2f})")
                applied.add(cid)
            rows.append(row)

    missing = set(changes) - applied
    if missing:
        print(f"ERROR: IDs not found in {args.csv_path}: {sorted(missing)}", file=sys.stderr)
        return 2

    print(f"Budget summary: buffs=+{pos_delta:.2f}, nerfs=-{neg_delta:.2f}, net={net_delta:+.2f}")
    if args.require_zero_sum and abs(net_delta) > args.zero_sum_tol + 1e-9:
        print(
            f"ERROR: Zero-sum budget violated (net={net_delta:+.2f}, max allowed +/-{args.zero_sum_tol:g}).",
            file=sys.stderr,
        )
        return 2

    if args.dry_run:
        print("DRY RUN: no file written.")
        return 0

    with args.csv_path.open("w", encoding="utf-8", newline="") as f:
        writer = csv.writer(f, lineterminator="\n")
        writer.writerows(rows)
    print(f"Updated {len(applied)} rows in {args.csv_path}.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
