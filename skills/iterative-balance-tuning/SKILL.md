---
name: iterative-balance-tuning
description: Use when iteratively balancing any game—competitive PvP (factions, classes, decks, weapons, fighters), PvE/roguelike/RPG difficulty curves (boss TTK, clear rates, build viability), or economy/strategy systems (faucets, sinks, pacing)—via headless simulation or structured telemetry. Prevents winrate oscillation, noise-chasing, power creep, rounding drift, and unrecoverable stat edits.
---

# Iterative Balance Tuning

## Overview

Game balance fails in predictable ways: editing on small-sample noise causes oscillation; nerfing outliers without a budget shifts every other entity out of band; tweaking high-leverage parameters late in convergence causes overshoot; and running long simulations on unvalidated data wastes hours.

This skill generalizes battle-tested lessons from high-volume competitive simulation into a **genre-agnostic balancing loop** built on six pillars: **noise-floor gating**, **budgeted edits (zero-sum or power-neutral)**, **empirical sensitivity calibration with lever hierarchy**, **fail-fast invariant validation**, **bias-free streaming simulation**, and **scoped per-round checkpoint commits**.

## Step 0: Classify Your Balance Problem

Before touching a single number, identify which archetype you are tuning:

| Archetype | Example Games | Primary Metric & Target | Conservation Law |
|---|---|---|---|
| **Zero-Sum PvP** | Card/deckbuilders, fighters, RTS, MOBA, auto-battlers, arena shooters | Non-mirror winrate band (`48–52%`, `49–51%`, `49.5–50.5%`), matchup polarity, P1/P2 symmetry | **Zero-Sum Budget:** `sum(+Δ) == sum(-Δ)` (weighted by lever sensitivity). Leave in-band entities untouched. |
| **PvE / Difficulty & Build Viability** | Roguelikes, action RPGs, platformers, tower defense, survival | Stage/boss clear rate (e.g. `65–75%` Normal, `20–35%` Hard), TTK, death rate, build spread | **Anti-Creep Budget:** Separate *relative build rebalancing* (power-neutral) from *global difficulty shifts* (curve tuning). Never mix both in one round. |
| **Economy & Pacing** | Strategy, city-builders, crafting, RPG economies, idle | Sink/faucet ratio, time-to-milestone, bankruptcy/deadlock rate, dominant-strategy rate | **Flow Conservation:** Track net faucet minus sink delta per round so currency neither inflates nor starves. |

See [references/genre-playbooks.md](references/genre-playbooks.md) for concrete tuning recipes per genre and for combining headless simulation with human playtests (`skills/playtest/SKILL.md`).

## Six Core Rules (Non-Negotiable)

1. **Noise Floor Gate (Measure Before Editing):** Never tune deviations smaller than `1.5 × SE`:
   - Binary outcomes (winrate, clear rate, survival rate): `SE = sqrt(p * (1 - p) / N)` (at `p = 0.50`, `SE = 50% / sqrt(N)`).
   - Continuous outcomes (TTK, score, run duration, net gold): `SE = sample_SD / sqrt(N)`.
   - Scale `N` up *first*, record a clean baseline at the new `N`, and only edit after measuring true performance.
2. **Budgeted Edits (Zero-Sum or Power-Neutral):**
   - In PvP, total power added across buffs MUST equal total power removed across nerfs (`|sum(+Δ) - sum(-Δ)| <= 1`). Leave in-band entities untouched so they stay stationary while outliers converge.
   - In PvE, decide explicitly whether a round is *option rebalancing* (keep mean clear rate fixed) or *difficulty shifting* (move the target curve).
3. **Empirical Sensitivity & Lever Hierarchy:** Do not guess step sizes. Estimate empirical sensitivity from the prior round:
   `S = |Δmetric| / |Δparam|`
   Then size each outlier's change: `Δparam = round((target - measured) / S)`.
   - Use **coarse levers** (damage/ATK, cost, cooldown, spawn rate, resource faucet) for large deviations (`> 3%` or `> 3 × SE`).
   - Switch to **fine levers** (HP/armor, small windup/cooldown tweaks, drop weights, secondary stats) once spread shrinks below `2%` or `2 × SE`.
   - When an earlier edit overshoots, **revert part of it cleanly** instead of piling compensating edits onto new entities.
4. **Fail-Fast Invariant Gate:** Run your data/schema validator (stat caps, min/max bounds, tag/keyword rules, cost curves, derived-file sync, level reachability) *before* launching any simulation or playtest batch. Never spend 30 minutes simulating invalid data.
5. **Bias-Free Streaming Simulation:**
   - Eliminate positional/order bias (pool P1 + P2 symmetrically in PvP; randomize spawn/map/order in PvE).
   - When parallelizing simulators that print integer-percent summaries (`%.0f%%`), `matches_per_shard` MUST evenly divide `100` (`10, 20, 25, 50, 100`) to prevent quantization drift.
   - Use disjoint deterministic seed striding (`seed_k = base_seed + k * stride`) so parallel shards reproduce monolithic runs with zero overlap.
   - Stream-filter stdout in memory—never dump verbose combat/frame logs to disk.
6. **Scoped Per-Round Checkpoint Commits:** After every completed round, stage and commit *only* the balance data files (never raw logs or unrelated code) with `N`, `in-band`, `SD`, and `spread` (or `mean`/`clear_rate`) in the commit message so any overshoot can be rolled back in one command.

## Quick Reference: Sample Size vs. Precision

### Binary Outcomes (PvP Winrate at `p = 50%` or PvE Clear Rate)

| Precision Tier | Target Band (PvP) | Non-Mirror `N` / Entity | Binomial `SE` (`p=50%`) | Reliable Action |
|---|---|---|---|---|
| Smoke | — | `20` | `±11.18%` | Crash / deadlock / sanity check only |
| Coarse | `48%–52%` | `200` | `±3.54%` | Fix major outliers (`> ±5%`) only |
| Mid | `49%–51%` | `2,000` | `±1.12%` | Standard tuning (`±1.5%–4%`) |
| Tight | `49.5%–50.5%` | `20,000` | `±0.35%` | Micro-tuning (`±0.5%–1.5%`) |

See [references/sample-size-math.md](references/sample-size-math.md) for non-50% clear-rate tables, continuous metric SE formulas, sensitivity calibration, and shard rounding proofs.

## Universal Iterative Loop

Execute each round in exact order:

1. **Validate Data & Measure Baseline at Target `N`:**
   Run your project's data/rule validator first, then collect baseline telemetry:
   ```powershell
   # Example: sharded headless PvP simulation
   python scripts/parallel_sim.py --cmd "<sim_cmd_template>" --preset pvp --matchups 121 --shards 40 --matches-per-shard 25 --workers 16 --out sim_round0.csv
   python scripts/analyze_balance.py sim_round0.csv --mode pvp --band 49.5 50.5 --matrix

   # Example: PvE encounter/build telemetry (clear_rate / TTK / score)
   python scripts/analyze_balance.py pve_round0.csv --mode pve --target 70.0 --band 65.0 75.0
   ```
   Monitor long runs via `progress.json` (written atomically by `parallel_sim.py`).

2. **Compute Budgeted Edit Plan:**
   - Partition entities into `HIGH (> upper)`, `OK (in-band)`, `LOW (< lower)`.
   - Ignore any entity whose `|z-score| < 1.5` (pure noise) unless needed to balance a zero-sum budget.
   - Compute `Δparam = round((target - measured) / S)` using empirical sensitivity `S` from the prior round.
   - Select lever granularity (coarse vs. fine) based on current spread.
   - Enforce the conservation law (`sum(+Δ) == sum(-Δ)` for PvP; power-neutral or explicit curve shift for PvE).

3. **Patch Parameters & Re-Verify Invariants:**
   ```powershell
   # Generic multi-column CSV patcher with bounds + zero-sum guard
   python scripts/patch_balance_csv.py data/units.csv --id-col id --group-col faction \
     --bounds atk:0:10,hp:1:20 --require-zero-sum --dry-run \
     WARRIOR:hp=12 MAGE:atk=4
   ```
   Re-run project-specific validators and derived-asset sync scripts *before* starting the next run.

4. **Re-Simulate & Checkpoint Commit:**
   - Run with the **same seed range** (`base_seed` + contiguous stride) so deltas reflect stat changes rather than RNG variance.
   - Commit *only* the balance data files:
     ```powershell
     git add <balance_data_files>
     git commit -m "balance: round N (N=20000: X/K in band, SD Y%, spread Z)"
     ```

5. **Stop Condition:** All `K/K` entities sit inside the target band at the required `N`, matchup polarity / edge-case checks pass, invariants pass, and the final checkpoint is committed. For player-facing feel and perceived fairness, follow up with human playtesting (`skills/playtest/SKILL.md`).

## Bundled Tools

Run all scripts via `python` relative to this skill folder (`skills/iterative-balance-tuning/`):

| Script | Purpose |
|---|---|
| `python scripts/parallel_sim.py` | Runs any headless simulator across a worker pool, stream-filters stdout in memory, enforces `100 % matches_per_shard == 0` for percent outputs, writes atomic `progress.json`, and outputs merged CSV + summary. Supports `--preset pvp` and generic `--preset kv` (`key=value`) outputs. |
| `python scripts/analyze_balance.py` | Analyzes balance CSVs in three modes: `--mode pvp` (pools P1/P2 non-mirror games, binomial SE, z-scores, SD, spread, NxN matchup matrix), `--mode pve` (binomial clear/success rates vs. target band), and `--mode metric` (continuous metrics like TTK, score, duration with sample SE). |
| `python scripts/patch_balance_csv.py` | Safely patches arbitrary numeric columns in any balance CSV (`ID:col=val,col2=val2` or `ID=v1/v2` with `--cols`), enforcing per-column `--bounds`, optional `--exempt-col`/`--exempt-tag` rules, weighted `--require-zero-sum`, and `--dry-run`. |

## Rationalizations & Counters

| Excuse | Reality |
|---|---|
| "Entity K is 47% at `N=200`, let's buff it before scaling up to `N=20,000`." | At `N=200`, `SE = ±3.54%`—`47%` is `-0.85σ` (pure noise). Editing before scaling up overfits noise and creates new outliers. Measure at high `N` first. |
| "Only 2 factions/classes are too strong, I'll just nerf them and leave the rest alone." | In zero-sum PvP, unbalanced nerfs push all other entities upward and knock borderline in-band options out the top. Balance `sum(+Δ) == sum(-Δ)`. |
| "Let's buff the weak weapons AND make the boss harder in the same round." | Coupling relative build balance with global difficulty hides which change caused which shift. Tune one axis per round. |
| "30 shards × 33 matches is close enough to 1,000." | `100 % 33 != 0`: integer-percent stdout lines introduce up to `±1.5%` quantization drift per cell. Use divisors of 100 (`10, 20, 25, 50, 100`). |
| "Redirect each shard to `shard_k.log` and parse afterward." | Verbose simulators emit ~1 MB/match (~100+ GB at scale), saturating disk I/O. Stream-filter stdout in memory and discard verbose logs immediately. |
| "Skip committing intermediate rounds; I'll commit once at the end." | A late overshoot wastes 30–60 minutes if you cannot revert cleanly to the exact prior round's data. Commit balance files after every completed round. |
| "I'll run the rule validator after the simulation finishes." | A single cap, schema, or cost violation invalidates the entire run. Validate and sync BEFORE launching the simulator. |

## Red Flags — Stop and Re-Check

- Editing any entity whose distance from target is smaller than `1.5 × SE`.
- Zero-sum PvP round where `|sum(+Δ) - sum(-Δ)| > 1` (weighted).
- Mixing relative option rebalancing and global difficulty shifts in the same PvE round.
- Launching parallel shards with overlapping seeds or writing raw combat/frame logs to disk.
- Staging unrelated files (`git add -A`) during a balance checkpoint commit.
- Optimizing AI-vs-AI numbers without checking whether the winning strategy is actually fun or degenerate for human players.
