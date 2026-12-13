---
name: markovjunior
description: "Generate 2D dungeons, puzzles and 3D voxel buildings with MarkovJunior rewrite rules (WFC author Maxim Gumin), or port its rule ideas to another language. Use for procedural maps, roguelike layouts, stairways, mazes and Sokoban-style levels that must stay connected."
---

# MarkovJunior

Programs are XML rewrite rules: match a pattern, replace it, repeat, in ordered stages. Source, 150+ models and rule images are in `../../libraries/com.github.mxgmn.markovjunior/` (MIT).

## Where to look

- `README.md` — concepts; `syntax.md` — node and attribute reference.
- `models/<Name>.xml` — one program each. Start from the closest: `NystromDungeon`, `River`, `StairsPath`, `Apartemazements`, `ModernHouse`, `SeaVilla`, `CarmaTower`, `SokobanLevel1`.
- `models.xml` — which programs run, with size, dimension and output settings.
- `source/` — C# interpreter. `resources/` — rule images, tilesets, palette.
- Author's gallery and write-ups (link only, not vendored): https://github.com/mxgmn/Blog

## Run

Needs the .NET 10 SDK and restores `SixLabors.ImageSharp` from NuGet (check its license before shipping it).

Copy the library into the game project first: every run **deletes all files in `output/`**. Trim `models.xml` to the models you need, then:

```powershell
dotnet run --configuration Release
```

2D results are PNG (or GIF frames), 3D results are MagicaVoxel `.vox`.

## Using it in a game

1. Prototype the rules here, then either export maps offline or reimplement the few nodes used in the game's language.
2. Connectivity is not automatic. It comes from how the rules are written (path, inference or observe nodes), so test reachability across many seeds.
3. Do not overwrite handcrafted levels.
