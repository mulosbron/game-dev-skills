#!/usr/bin/env python3
"""
Bundled quick-verification entrypoint for the boids-2d-flocking skill.
Delegates to scripts/python/verify_benchmarks.py when run inside the skillset package.
"""

import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
BENCH = ROOT / "scripts" / "python" / "verify_benchmarks.py"

if not BENCH.exists():
    print(f"Benchmark script not found at {BENCH}", file=sys.stderr)
    sys.exit(1)

sys.exit(subprocess.call([sys.executable, str(BENCH), *sys.argv[1:]]))
