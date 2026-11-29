# FIH Pack 08 — legendary encounters

Current integrated game (`main.py`): regional legends can bite before the index
is complete and can be caught repeatedly with the required rod/spot. Unlocks
require the complete index; milestone rewards are awarded once. Losing returns
to fishing with a snap cue and text. See [current checks](docs/CATCH_FLOW_VALIDATION.md).
The original standalone asset-preview notes below are historical.

Extract into the FIH project root. The updated preview needs the master asset library and Pygame (`pip install pygame`). Run `python preview_bosses.py`. Keys: 1–6 choose encounter; WASD/arrows move the hook; hold Space to rise and release to fall during vertical reeling; R retries after escape or Game Over; Esc quits.

Regional sprites use 96×64 RGBA canvases and the final boss 128×96. The artwork is a nearest-neighbor enlargement of the existing Pack 05 fish sprites, with subtle bob, squash, accent and capture animations. `data/bosses.json` stores frame paths, required rods, time constraints, rewards and initial balance. `boss_manifest.json` lists shared assets. Animation frames are separate transparent PNGs. The second final-boss phase uses a new palette and mixed attacks at 50% resistance. A completed vertical reel lowers resistance by 25%; a failed reel damages the line and returns to an attack round if the line survives.

The preview starts with the required rod's resilience and control stats; it intentionally bypasses collection/time/level gates to test each boss directly. Full game integration must enforce those requirements using `fish.json` and `fishing_rules.py` from Pack 05, save progress, award first-capture rewards, and unlock the next region. The preview does not award actual inventory or gold. No player health, character death, or bait costs. A failed line loses one attempt; three failures produce Game Over; retry restores the encounter, not the entire save. The fish resistance bar is the boss health equivalent. Confirm that the instructor accepts fishing attempts instead of lives. All values are initial design targets, not playtested. `boss_rules.py` is a reference battle engine, not the completed game. 
