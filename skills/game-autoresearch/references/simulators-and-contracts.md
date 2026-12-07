# Game Autoresearch Bench — Architecture & Contract Reference

## Repository Layout (`libraries/com.github.gameautoresearch.gameautoresearch`)

```text
harness/              # Uniform Terminus-2 research harness for all 7 games
simulators/           # 7 active games: native engines, envs, training, autoresearch/
  clash/              # Clash Royale
  doudizhu/           # Dou Dizhu (card game)
  generals/           # Generals.io (real-time territory strategy)
  hex/                # Hex 13x13 (board game)
  pokemon/            # Pokémon (Showdown-based battle env)
  polytopia/          # Polytopia (4X turn-based strategy; run relative cmds from simulators/polytopia)
  tavern/             # Hearthstone Battlegrounds (auto-battler)
vendor/
  engines/            # Pinned upstream engines/oracles with local patches retained
  upstream-git/       # Upstream commit pins and provenance manifests
reports/              # Per-game contract smoke readouts & historical results
docs/                 # benchmark-contracts.md, compute-defaults.md, repository-layout.md
tools/                # restore_upstream_metadata.py, check_layout.py, check_benchmark_contracts.py, check_local.py
external-website/     # Public research article and interactive match replays
evidence/             # Gitignored local receipts, checkpoints, and ledgers
```

## Task Variants
1. **`recipe`**: Agent modifies training loop, RL algorithm hyperparameters, opponent sampling/self-play, reward shaping, or data/eval pipeline while respecting the frozen compute budget.
2. **`network`**: Agent modifies neural network architecture (encoders, attention/GNN/CNN backbones, action heads) under the same compute contract.

## Complementarity with `game-dev-skills`
- Use **`game-ai-adversarial-search`** when building classical/hybrid game-playing search agents (MCTS, Minimax, Alpha-Beta, ISMCTS, CFR) for custom games.
- Use **`game-autoresearch`** when benchmarking autonomous RL policy-training agents, designing reproducible compute-budgeted RL contracts, or reusing the 7 game simulators and Harbor Terminus-2 harness patterns.

## License & Provenance
- Original benchmark code is **MIT** licensed.
- Vendored engines (`vendor/engines/`) and Showdown assets (`external-website/src/showdown/MANIFEST.json`) retain their respective upstream licenses and notices.
