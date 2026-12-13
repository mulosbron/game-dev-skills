# Genre-Specific Balance Playbooks

Use the same 5-step iterative loop from `SKILL.md`, adapting **metrics**, **levers**, and **invariants** to your genre.

---

## 1. Zero-Sum Competitive PvP (Card, Fighting, RTS, MOBA, Auto-Battler)

- **Primary Metrics:** Non-mirror winrate per faction/class/deck/character, global P1/side winrate, NxN matchup polarity (watch for >65/35 hard counters), average match length, draw/timeout rate.
- **Target Bands:** `48–52%` (early), `49–51%` (mid), `49.5–50.5%` (ship-ready).
- **Conservation Law:** Strict **Zero-Sum Budget** (`sum(+Δ) == sum(-Δ)`). Never nerf only the top 2 without buffing the bottom 2.
- **Hidden Trap — AI Blind Spots:** Headless bots often overvalue raw stats and undervalue complex combos, bluffing, or positioning. After converging AI-vs-AI winrates, run a sanity check with human players (`skills/playtest/SKILL.md`) or stronger search AI (`skills/game-ai-adversarial-search/SKILL.md`) to ensure combo/skill-cap strategies are not secretly broken.
- **Invariants to Gate Before Sim:** Stat caps, cost curves, deck/roster legality, unique/keyword restrictions, derived localization/JSON sync.

---

## 2. PvE Action, Roguelike & RPG (Difficulty Curve & Build Viability)

- **Primary Metrics:**
  - *Difficulty axis:* Stage/boss clear rate (e.g., `70–85%` early stages, `50–65%` mid, `25–45%` final boss), Time-to-Kill (TTK), damage taken per encounter, healing consumption.
  - *Viability axis:* Clear-rate spread across classes/weapons/builds (target spread `< 8–10%`), pick-rate / win-rate correlation.
- **Conservation Law:** **Axis Separation.** Run *build-viability rounds* with enemy stats frozen (keep average clear rate constant by balancing buffs/nerfs across builds). Run *difficulty-curve rounds* with build ratios frozen (scale enemy HP/damage/density globally).
- **Paired Seeds:** Always run variants on the exact same seed list so room layouts and RNG drops cancel out.
- **Invariants to Gate Before Sim:** Reachability (`level_pipeline.py validate`), non-negative HP/cooldowns, valid loot table weights (sum > 0), no infinite-loop stun/invulnerability combos.

---

## 3. Economy, Strategy & City-Builder Systems

- **Primary Metrics:** Faucet-to-sink ratio per phase (early/mid/late), time-to-milestone (turns/minutes to reach Tier 2/3/endgame), bankruptcy/soft-lock rate (`target = 0%`), dominant-strategy win/efficiency gap.
- **Conservation Law:** **Flow Conservation.** When increasing an income faucet, check whether a sink or tier cost must scale to preserve pacing. Track currency reserves at fixed checkpoints (`T=5m, 15m, 30m` or `Turn 10, 25, 50`).
- **Levers:** Start with multiplicative rates (production speed, upkeep %, tier cost) for coarse pacing; finish with flat offsets (starting resources, build time, storage cap) for fine tuning.
- **Invariants to Gate Before Sim:** Positive net progression path from starting state, no infinite arbitrage loops (buy-craft-sell > 1.0), no unreachable tech-tree dependencies.

---

## 4. Hybrid Loop: Headless Simulation + Human Playtesting

Simulation excels at **statistical convergence** (`N = 2,000–20,000`); human playtesting (`skills/playtest/SKILL.md`) excels at **perceived fairness, fun, and degenerate exploits**.

| Phase | Method | Goal |
|---|---|---|
| 1. Prototype | Human playtest (`N >= 5`) | Verify core loop is fun and readable; fix broken mechanics before tuning numbers. |
| 2. Coarse Balance | Headless sim (`N = 200–2,000`) | Eliminate gross outliers, soft-locks, and 70/30 blowouts. |
| 3. Mid/Tight Balance | Headless sim (`N = 2,000–20,000`) | Converge winrates/clear-rates/TTK into target bands using zero-sum / budgeted rounds. |
| 4. Perceived Fairness | Human playtest (`N >= 5`) | Catch "mathematically 50% but feels unfair" mechanics (high-variance RNG, uninteractive stalls, unreadable telegraphs). |
| 5. Final Lock | Regression sim + checkpoint commit | Verify feel adjustments didn't break statistical balance; tag release balance commit. |
