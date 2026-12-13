# Sample-Size Math, Sensitivity Calibration & Sharding Proofs

## 1. Noise Floor: Binomial vs. Continuous Metrics

### 1A. Binary Outcomes (PvP Winrate, PvE Clear Rate, Survival Rate)

For an entity observed over $N$ independent trials with true success probability $p$:

$$\text{SE} = \sqrt{\frac{p(1 - p)}{N}}$$

At $p = 0.50$ (symmetric PvP), $\text{SE}$ reaches its maximum: $\text{SE} = 0.50 / \sqrt{N}$.
For an $F$-entity round-robin running $M$ matches per ordered pair $(A \text{ vs } B)$ and $(B \text{ vs } A)$:

$$N = 2(F - 1)M$$

| Non-Mirror / Trial `N` | `SE` at `p = 50%` (PvP) | `SE` at `p = 70%` (PvE) | 95% CI (`p = 50%`) | Recommended Action |
|---:|---:|---:|---:|---|
| `20` | `±11.18%` | `±10.25%` | `±21.9%` | Smoke / crash test only |
| `100` | `±5.00%` | `±4.58%` | `±9.8%` | Extreme outlier check (`> ±8%`) |
| `200` | `±3.54%` | `±3.24%` | `±6.9%` | Coarse pass (`48–52%` initial) |
| `1,000` | `±1.58%` | `±1.45%` | `±3.1%` | Early-mid tuning (`±2.5%+`) |
| `2,000` | `±1.12%` | `±1.02%` | `±2.2%` | Mid-precision (`49–51%`) |
| `20,000` | `±0.35%` | `±0.32%` | `±0.7%` | Tight micro-tuning (`49.5–50.5%`) |
| `50,000` | `±0.22%` | `±0.20%` | `±0.4%` | Ultra-tight (`49.7–50.3%`) |

### 1B. Continuous Outcomes (TTK, Run Duration, Score, Net Currency)

For a continuous metric with sample standard deviation $s$ across $N$ runs:

$$\text{SE} = \frac{s}{\sqrt{N}}, \qquad z = \frac{\bar{x} - \mu_{\text{target}}}{\text{SE}}$$

Required sample size to achieve a target half-width margin $E$ at ~95% confidence:

$$N \ge \left(\frac{1.96 \cdot s}{E}\right)^2$$

**Universal Noise-Floor Rule:** Do not edit an entity whose $|z| = |\text{measured} - \text{target}| / \text{SE} < 1.5$ unless balancing a zero-sum budget or making a final `±1` boundary nudge.

---

## 2. Removing Positional & Order Bias

### PvP (First-Player / Side Advantage)
Always evaluate ordered pairs symmetrically (`A_vs_B` and `B_vs_A`) with equal match counts, and exclude mirror matches (`A_vs_A`):

$$\text{wins}(A) = \sum_{B \neq A} \left( \text{P1\_wins}(A \text{ vs } B) + \text{P2\_wins}(B \text{ vs } A) \right)$$

Every entity plays half its matches as P1/Side-A and half as P2/Side-B against every opponent, cancelling global first-player or map-side asymmetry out of per-entity winrates. Track global P1 winrate separately to tune first-player compensation rules (e.g., extra starting resource, coin, draw, or spawn offset).

### PvE & Economy (Seed / Order Bias)
When comparing builds, weapons, or patches, run the **exact same seed set** across variants (paired comparison). Paired seeds reduce variance dramatically because both variants face identical level layouts, RNG rolls, and enemy spawns.

---

## 3. Empirical Sensitivity Calibration & Lever Hierarchy

Never guess step sizes blindly. Measure empirical sensitivity $S$ from the previous round:

$$S = \frac{|m_{\text{after}} - m_{\text{before}}|}{|\Delta\text{param}|}$$

Compute the next round's edit magnitude:

$$\Delta\text{param}_i = \text{round}\!\left(\frac{m_{\text{target}} - m_i}{S}\right)$$

### Typical Lever Granularity Across Genres

| Genre | Coarse Levers (Large Deviations) | Fine Levers (Micro-Tuning) |
|---|---|---|
| **Card / Deckbuilder** | Card cost, ATK on high-leverage keyword units (`rush`, `aura`, `shield`) (`~0.6–1.1%` / pt) | HP on common units (`~0.35–0.5%` / pt) |
| **Action / RPG / Roguelike** | Base damage, cooldown, attack speed, crit multiplier, enemy wave count | Max HP, armor/resistance, stamina cost, telegraph/windup ms, drop weights |
| **RTS / MOBA / Fighting** | Unit cost, build time, range, frame startup/advantage, ability scaling | Base HP, movement speed, projectile speed, regen rate |
| **Economy / Strategy** | Resource faucet rate, building cost, tech tier unlock threshold | Maintenance upkeep, trade ratio, storage cap, secondary bonus % |

### Conservation Laws
- **Zero-Sum PvP:** Enforce weighted budget balance so the field mean stays anchored:
  $$\sum_{i \in \text{buff}} w_i \Delta\text{param}_i = \sum_{j \in \text{nerf}} w_j |\Delta\text{param}_j|$$
- **Diminishing-Step Rule:** As spread shrinks below `2.0%` (or `2 × SE`), switch from coarse levers to fine levers and cap per-entity adjustments to `±1` or `±2` units per round. If a prior edit overshot, revert part of it rather than layering new edits onto untouched items.

---

## 4. Exact Integer-Percent Shard Divisor Proof

Many headless simulators print integer-rounded percentages (`P1:52% P2:48%`). When reconstructing integer win counts from a shard of $m$ matches per cell:

$$\hat{k} = \text{round}\!\left(\frac{\text{round}(100 k / m) \cdot m}{100}\right)$$

This reconstruction is **100% exact ($\hat{k} = k$ for every integer $0 \le k \le m$)** if and only if $100k / m$ is an integer for every $k$:

$$100 \bmod m = 0 \implies m \in \{1, 2, 4, 5, 10, 20, 25, 50, 100\}$$

Non-divisors (e.g., $m = 33$ or $m = 40$) introduce systematic quantization drift up to $\pm 0.5\%$–$1.5\%$ per cell. Example: `shards=40, matches_per_shard=25` gives `1,000` matches/cell with **zero quantization error** and clean load balancing across 16–32 CPU cores.

*(If your simulator outputs raw win counts or 4+ decimal floats instead of integer percents, quantization drift does not apply and any shard size is exact.)*

---

## 5. Disjoint Seed Striding

If a simulator seeds match $i \in [0, m-1]$ as `seed(base_seed + offset(pair) + i)`, giving shard $k$ the seed:

$$\text{seed}_k = \text{base\_seed} + k \cdot m$$

reproduces the **exact same** $m \cdot K$ match seeds as a single monolithic run with `--matches=$(m * K) --seed=base_seed`, with zero overlap. Always verify that `offset(pair)` spacing exceeds $m \cdot K$; if not, set `--seed-stride` to a value strictly larger than `max(offset) + m`.
