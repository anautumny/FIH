# Initial library audit

Read all 15 original root README files and all reusable Python helpers/previews before
implementation. See `audit_results.json` for reproducible reference/decode counts
and `PROJECT_BRIEF.md` for the unchanged requested design.

## Inventory and verified findings

- 707 asset PNGs; 55 reference preview PNGs; 38 audio files (14 OGG, 24 WAV).
- 22 root/data JSON files; 811 unique root-relative asset/data/preview references.
- 31 fish: five regular plus one regional boss in each of five regions, plus
  the Abyssal Serpent. 16 rods, 8 baits, 6 bosses and 6 level-registry entries.
- All referenced files exist. PNG dimensions match manifest records. All 762
  images and 38 audio files decoded using Pygame 2.6.1 / Python 3.12.10.
- Production maps preserve fishing zone IDs; all fish locations resolve.
  Required boss rods exist and support their full weight ranges.
- The original six `test_vertical_reeling.py` tests executed successfully.
- Fish merchants intentionally have feet at y=161, behind counters; walkable
  ground is y=176. Keep their recorded coordinates rather than forcing all NPCs
  to share the player's foot position.

No art, database statistics, prices, identifiers or preview scripts need replacing.

## Missing integration

There was no game entry point, application architecture, integrated state manager,
player/equipment controller, inventory/economy, progression controller, save
manager, continuous time system or actual production menu. Preview interactions
only print messages. Preview inventory is sample data; it is not persistent.

## Outdated assumptions and potential bugs

1. `README.md` describes the earliest shared environment, not an integrated game.
   Use README_MASTER plus V4/V3 updates and current production level JSON.
2. `preview_fishing.py` forces rarities, allows all rods and bypasses weight/time/
   spot eligibility. `preview_bosses.py` bypasses unlock requirements. The UI demo
   gives two islands access. None of these shortcuts belongs in game progression.
3. Some historical screenshots contain sample text, values and earlier scenery;
   they are reference art, not screens to blit as working interfaces.
4. `boss_rules.Encounter` uses control/resilience copied into the boss database,
   not a passed equipped rod. It also hardcodes 100 line/resistance, three attempts
   and 25 resistance loss. Adapt those at boss integration; do not change balance
   silently. Its final phase already switches at <=50% resistance.
5. Some previews draw foreground props before the player. Preserve explicit world
   layers so stall counters can correctly occlude actors.
6. `hud_v4.py` creates fonts and scales icons each draw; `vertical_ui.py` owns its
   own image cache. Adapt them to shared caches when integrating gameplay.
7. `AudioManager` originally raised on unavailable audio hardware. Provide silent
   fallback, retain effect caching and start music on state entry, not each frame.
8. Older Python reads omit UTF-8. New code must specify UTF-8 and resolve paths
   from source location, independent of the working directory.
9. `target_width` is legacy horizontal logic; production must use vertical control
   height. No hit counters or horizontal timing UI should be introduced.
10. `balance_report.json` assumes every catch succeeds and predates Banago's reef
    spot. It is not evidence of real-time balance or a fully playable progression.
11. All five Balaring regular fish are available at any time. This is valid data,
    not a reason to invent day/night restrictions. Later regions have night gates.
12. Python/Pygame were missing from usable PATH (`py` reported no installed
    Python). An explicit Python 3.15 executable exists but has no Pygame. A local
    Python 3.12.10 runtime and Pygame 2.6.1 were downloaded under `.runtime/` for
    execution. System Python was not modified.

## Reproduce

From the root with Python/Pygame available:

```powershell
python tools/audit_project.py --decode --output docs/audit_results.json
python -m unittest discover -v
```

On this workspace use `.\.runtime\python.exe` in place of `python`.
