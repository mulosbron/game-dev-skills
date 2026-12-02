#!/usr/bin/env python3
"""Script 06: Master Runner executing all non-interactive Stanford Game AI demos."""

from __future__ import annotations

import importlib.util
import os
import sys

SCRIPTS_DIR = os.path.dirname(os.path.abspath(__file__))
ROOT_DIR = os.path.dirname(SCRIPTS_DIR)
sys.path.insert(0, ROOT_DIR)


def _run_module(filename: str) -> None:
    path = os.path.join(SCRIPTS_DIR, filename)
    spec = importlib.util.spec_from_file_location(filename[:-3], path)
    assert spec is not None and spec.loader is not None
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    mod.run()


def main() -> None:
    demos = [
        "02_buckets_policy_matrix.py",
        "03_expectiminimax_coin_buckets.py",
        "04_alpha_beta_tracer.py",
        "05_depth_limited_eval_demo.py",
    ]
    for idx, script in enumerate(demos, start=1):
        print(f"\n{'=' * 72}\n[{idx}/{len(demos)}] Running {script}\n{'=' * 72}")
        _run_module(script)
    print("\nAll non-interactive demos completed successfully.")


if __name__ == "__main__":
    main()
