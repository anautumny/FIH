# FIH — Master asset library

**Development update:** [README_GAME.md](README_GAME.md) documents the integrated
eight-phase game. [docs/ROADMAP.md](docs/ROADMAP.md) records completed milestones
and validation. The historical asset-library notes below remain applicable
to the standalone previews.

The current catalog contains 63 catch types: 56 required fish, six secrets and one optional Trash item. Island
indexes grow from 9 to 13 entries. See [README_fish.md](README_fish.md) for
weight-based values, collection rules and the RAFFISHING expansion credits.

All eleven packs merged in numerical order. Pack 10 replaces five earlier files so current region labels and fishing spots are retained. This is the asset library with separate preview scripts, not the integrated game. Extract to a fresh directory to avoid overwriting your work.

Run `python -m pip install pygame`, then use individual `preview_*.py` scripts (or `preview.py` for pack 1). No full game main.py is provided. See individual READMEs for controls. Some UI reference screenshots may still contain sample values or older labels; dynamic gameplay should use the updated data and UI navigation.

## Packs
- 01_shared_environment.zip
- 02_characters.zip
- 03_fishing.zip
- 04_balaring_harbor.zip
- 05_fish.zip
- 06_rods.zip
- 07_baits.zip
- 08_bosses.zip
- 09_ui.zip
- 10_remaining_regions.zip
- 11_audio.zip

## Files replaced by Pack 10
- `data/bosses.json`
- `data/fish.json`
- `previews/ui/03_level_select.png`
- `previews/ui/16_region_complete.png`
- `ui_navigation.py`

Audio file decode and ZIP integrity checked; live Pygame integration and listening remain unverified. See CREDITS_MASTER.txt.

## Vertical reeling update
Use `preview_fishing.py` and `preview_bosses.py` to test the shared vertical reel. See `README_VERTICAL_REELING.md` for integration and controls. All eleven original packs are present; the updated fishing UI and data replace earlier timing-bar versions.

## V4 compact UI
See README_UI_V4.md for the revised HUD and fishing preview.
