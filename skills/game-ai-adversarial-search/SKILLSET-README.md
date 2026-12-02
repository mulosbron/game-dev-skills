# Stanford Game AI Skillset (Skills, Tools & Scripts)

A complete, zero-external-dependency (pure Python 3) **skillset** covering every theoretical model, algorithm, agent capability (**Skills**), reusable tool (**Tools**) and runnable script (**Scripts**) extracted from the Stanford CS221 **"Games"** lecture transcript (`01:20:54`).

---

## Package Layout

```text
game_ai_skillset/
├── README.md                                  # Overview and usage guide
├── skillset_manifest.json                     # Machine-readable catalog of all skills, tools and scripts
├── skills/                                    # Standard SKILL.md definitions for agents
│   ├── game-formalizer/SKILL.md               # Modeling two-player, zero-sum, turn-based games
│   ├── adversarial-search-solver/SKILL.md     # Policy Evaluation, Expectimax, Minimax, Expectiminimax and bound theorems
│   ├── alpha-beta-optimizer/SKILL.md          # Alpha-Beta pruning, move ordering and complexity optimization
│   └── evaluation-function-designer/SKILL.md  # Depth-limited search and feature-based Eval(s) design
├── tools/                                     # Reusable Python library + CLI + JSON tool schemas
│   ├── tool_schemas.json                      # JSON schemas for LLM / agent integration
│   ├── game_engine.py                         # Abstract Game class + BucketsGame, CoinBucketsGame, HalvingGame, TreeGame
│   ├── solvers.py                             # policy_evaluation, expectimax, minimax, expectiminimax, alpha_beta_search
│   ├── eval_framework.py                      # Linear feature-based evaluation (w · φ(s)) and move orderer
│   ├── complexity_calculator.py               # O(b^{2d}), O(b^{1.5d}), O(b^d) complexity and depth-gain calculator
│   └── cli_tool.py                            # Unified single-command CLI tool
├── scripts/                                   # Standalone scripts running every lecture example
│   ├── 01_play_halving_game.py                # Interactive Halving Game (Human vs Human / Human vs Minimax)
│   ├── 02_buckets_policy_matrix.py            # 2x2 policy interaction matrix and verification of 3 Minimax inequalities
│   ├── 03_expectiminimax_coin_buckets.py      # Buckets game with a coin flip (chance node) added (V = -2)
│   ├── 04_alpha_beta_tracer.py                # Step-by-step Alpha-Beta pruning tracer and branch-order comparison
│   ├── 05_depth_limited_eval_demo.py          # Depth-limited Minimax + Eval(s) + move-ordering comparison
│   └── 06_run_all_demos.py                    # Runs all non-interactive demos at once
└── tests/
    └── test_skillset.py                       # Test suite verifying all algorithms, theorems and CLI commands
```

---

## Quick Start

Runs in any environment with Python 3.9+ and no extra packages:

```bash
# 1. Verify the package by running all tests
python3 -m unittest discover -s tests -v

# 2. Run all lecture demos at once
python3 scripts/06_run_all_demos.py

# 3. Interactive Halving Game (play against the Minimax agent, n=15)
python3 scripts/01_play_halving_game.py --n 15 --opponent minimax

# 4. Use the unified CLI tool
python3 tools/cli_tool.py bounds
python3 tools/cli_tool.py solve --game halving --n 15 --algorithm alpha-beta
python3 tools/cli_tool.py solve --game coin-buckets --algorithm expectiminimax
python3 tools/cli_tool.py complexity --branching 35 --depth 50
```

---

## Lecture Coverage Map

| Time Range | Lecture Topic | Related Skill / Tool / Script |
| :--- | :--- | :--- |
| `00:01 - 15:08` | Game trees, two-player zero-sum formalization, Chess & Halving Game | `skills/game-formalizer`, `tools/game_engine.py`, `scripts/01_play_halving_game.py` |
| `15:08 - 26:04` | Deterministic/stochastic policies, Policy Evaluation ($V_{\text{eval}}$) | `skills/adversarial-search-solver`, `tools/solvers.py` |
| `26:04 - 38:11` | Expectimax ($V_{\text{exptmax}}$) and Minimax ($V_{\text{minimax}}$) | `skills/adversarial-search-solver`, `tools/solvers.py`, `scripts/01_play_halving_game.py` |
| `38:11 - 52:24` | 2x2 policy matrix and Minimax bound inequalities (`1, -5, 2, 5`) | `skills/adversarial-search-solver`, `scripts/02_buckets_policy_matrix.py` |
| `52:24 - 56:56` | Expectiminimax and chance (coin) nodes (`V = -2`) | `skills/adversarial-search-solver`, `scripts/03_expectiminimax_coin_buckets.py` |
| `56:56 - 01:02:55` | $O(b^{2d})$ complexity, depth-limited search and feature-based `Eval(s)` | `skills/evaluation-function-designer`, `tools/eval_framework.py`, `scripts/05_depth_limited_eval_demo.py` |
| `01:02:55 - 01:20:48` | Alpha-Beta pruning, interval intersection, move ordering ($O(b^d)$, $O(b^{1.5d})$) | `skills/alpha-beta-optimizer`, `tools/solvers.py`, `scripts/04_alpha_beta_tracer.py` |
