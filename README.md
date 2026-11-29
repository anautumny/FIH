# FIH — Fish, Index, Hunt

A pixel-art fishing adventure by **RAFFISHING**, with five islands, legendary
bosses, secret catches, a fish collection and vertical reeling.

**[Download FIH.exe for Windows 64-bit](https://github.com/anautumny/FIH/releases/latest/download/FIH.exe)**

Download the executable and double-click it to play. Python is included;
no separate installation is required. [View releases and checksums](https://github.com/anautumny/FIH/releases).

![FIH fish mascot](assets/app/fih-icon.png)

**Integrated application:** see [README_GAME.md](README_GAME.md) to run the
completed eight-phase game with `main.py` or `launch.cmd`. The historical pack
documentation below is preserved.

For repository contents, ignore rules and manual GitHub setup, see
[Preparing FIH for GitHub](docs/GITHUB_SETUP.md).

Developers: double-click `build-exe.cmd` to create `dist/FIH.exe` locally.
See [Windows build and icon instructions](docs/WINDOWS_BUILD.md).

## Original environment pack notes

A starter art pack for Fish, Index, Hunt, using a low-detail cinnamon coastal palette and a side-view perspective. All source sprites are native-resolution RGBA PNG files. Terrain and water fill tiles are intentionally opaque; scenery sprites have transparent backgrounds. Use nearest-neighbor scaling (`pygame.transform.scale`, not `smoothscale`).

## Run the preview

```sh
python -m pip install pygame
python preview.py
```

A/D or arrow keys scroll the sample landscape. Press 1–4 to switch morning, afternoon, sunset and night; Esc exits. The water loops at 3 frames per second. The scene is an environment test, not a playable level. Python and Pygame are the only preview dependencies.

## Contents

- `assets/environments/shared/tiles/`: 16x16 repeating terrain, grass and sand surface tiles, slope decorations.
- `water/`: 16x16 surface, shallow, deep and transparent ripple animation frames (00–02).
- `docks/`: 16x16 modular platform planks, end pieces, supports and ladder.
- `decorations/vegetation/`: trees (48x64), palm, bush, flowers and tufts.
- `decorations/props/`: rock, crate, barrel, fence, lamp and shell.
- `sky/`: four 480x270 background PNGs.
- `demo_map.json`: example pixel positions and render order; props are bottom-anchored. No collision data; the game must define walkable ground, platforms and fishing positions separately.
- `asset_manifest.json`: every asset's exact dimensions and format.
- `previews/`: static sample images and a labeled catalog; for reference, not gameplay sprites. The night/sunset static samples show the sky change; the live preview also applies a tint to foreground art.

Copy `assets/` into the FIH project root. The island-specific buildings, character animations, fish, rods, boss assets, UI and audio belong to subsequent packs. These images are original programmatically drawn starter assets, not extracted from a commercial game. Confirm with your professor that AI-assisted programmatic art is permitted before submitting.

The preview script has been syntax-checked; Pygame was unavailable in the asset creation environment, so it has not been executed here.
