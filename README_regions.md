# FIH Pack 10 — Remaining fishing regions

Extract in order after Packs 01–09 into the same FIH project root. Allow replacement of `data/fish.json`, `data/bosses.json`, `ui_navigation.py`, `previews/ui/03_level_select.png` and `previews/ui/16_region_complete.png`. These are intentional compatibility updates. Back up any personal edits first. The original earlier ZIP files are not altered. Rod and bait databases already use level IDs; no changes are necessary. Existing saves and sprite identifiers stay stable. Old UI icon filenames are internal identifiers, not visible names.

## Layouts
- Level 2: Banago Coast — tropical shoreline; regular_spot and reef_spot (Lionfish and Coral Jellyfish), legendary_spot.
- Level 3: Sipalay Shores — pine-lined shores; regular_spot has day and night catches, legendary_spot requires night.
- Level 4: Patag Highlands — mountain pools and crystal formations; regular_spot and legendary_spot.
- Level 5: Mambulac Depths — ruins and dark water; regular_spot includes Void Angler at night, legendary_spot.
- Final: The Abyss — direct encounter backdrop, final_arena, no shops or walking. Use Pack 08 for actual boss preview.

All locations are fictional game environments inspired by names, not geographic reconstructions. Shared docks, merchants, player art and basic building shapes are reused to reduce scope. Region-specific water has 3 frames per layer. A 480x270 viewport scrolls over each map. All assets use native-resolution PNGs.

## Test
Install pygame if needed (`python -m pip install pygame`) and run `python preview_regions.py` from your extracted project. 1–6 selects any map for testing only; A/D or arrows walks, T cycles time, E inspects nearby NPC, F inspects fishing zone, Tab switches character, Esc exits. Production level locks, shops and fishing are not implemented in this map preview. Integrate `data/levels.json` for region mapping and `data/fish.json` for eligibility. When simulating Banago, include both regular_spot and reef_spot; the Pack 05 original economy report predates this change. Prices, weights, rod IDs, bait IDs and boss mechanics remain unchanged.

Validation: all referenced map assets and fish zone IDs checked against the earlier packs, sprite sizes recorded, Python parsed, ZIP integrity checked. No live Pygame run in this environment (Pygame unavailable). Rebalance actual gameplay after integration.
