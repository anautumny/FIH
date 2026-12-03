# FIH — Fish, Index, Hunt

A pixel-art fishing adventure by **RAFFISHING**. Explore five islands, collect
fish, upgrade your rods and bait, and face legendary catches on your way to
the Abyss. Time your shake prompts and control the vertical reeling bar to land
your catch. Sell fish to fund better equipment, star your favorites, and fill
your fish index to unlock new shores.

**[Download FIH.exe for Windows 64-bit](https://github.com/anautumny/FIH/releases/latest/download/FIH.exe)**

Download and double-click `FIH.exe` to play; Python is bundled.
[Releases and checksums](https://github.com/anautumny/FIH/releases).

![FIH mascot](assets/app/fih-icon.png)

## Display and controls

The game opens in a resizable window that fits your screen. Open **Display**
from the title or pause menu to turn fullscreen on or off. **F11** or
**Alt+Enter** also switches modes. Your fullscreen preference is saved.
The whole game stays visible when resizing; black borders preserve its shape.

| Keys | Action |
| --- | --- |
| A / D or Left / Right | Walk |
| E | Talk to merchants and guides |
| 1 | Hold or stow your rod |
| F | Cast or pull back your line |
| Q / W / E / R | Time the shake prompts |
| Space | Hook a bite; hold/release to control reeling |
| 2 / I | Equipment bag |
| 3 / B | Fish index |
| Backtick | Fish inventory |
| M | Sea chart |
| Esc / F1 | Pause / full controls |

The Windows download keeps progress and preferences in `%LOCALAPPDATA%\FIH\saves`.
Replacing the executable preserves your adventure. The source version uses
the local `saves/` folder.

## Run from source

Use Python 3.12 with Pygame:

```powershell
python -m pip install -r requirements.txt
python main.py
```

On Windows, `launch.cmd` also starts the game. Optional launch arguments include
`--scale 1` through `--scale 4` and `--no-audio`; the window still fits the screen.

## Build and check

```powershell
python -m pip install -r requirements-build.txt
python -m unittest discover -s tests
python -m unittest test_vertical_reeling
python tools/audit_project.py --decode
python tools/build_exe.py
```

Build on Windows, or use `build-exe.cmd`, to create `dist/FIH.exe`.
The build includes game assets, data and this README. Local saves, test output,
Python installations and build folders are ignored by Git and excluded from
the download. Tests and their original-data fixtures support future fixes.

## Credits

**RAFFISHING** — Matt Daniel Delotavo, Gerald Orillo, Raffy Ramos,
and Karl John Troy Cuello.

Created as a college fishing adventure project with ChatGPT assistance for
code, original procedural pixel art, synthesized music and sound effects.
OpenAI image generation also assisted with the mascot, expanded fish and bait
sprites, novelty catches, inventory icons and rod-shop detail. Production
art uses the game's native pixel sizes and palette. No third-party game
sprites, recordings or sample libraries were intentionally incorporated.

- **Pygame** provides rendering, input and audio.
- **Spleen 2.2.0**, by Frederic Cambus, copyright 2018–2026, supplies the main
  bitmap fonts under BSD 2-Clause. Its full license and source fonts are in
  [assets/fonts/spleen](assets/fonts/spleen/LICENSE).
- **X.Org Misc Fixed 4×6** supplies compact labels. Its original copyright
  notices are preserved in [assets/fonts/misc-fixed](assets/fonts/misc-fixed/COPYING).
