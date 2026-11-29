# Global catches, popup cleanup and larger item icons

Executed 2026-11-29 with the bundled Python/Pygame runtime. This update follows
the user's requests for a Cennedy Jay-inspired fish, rare underwear Trash,
caught-only optional entries, removal of popup inventory counts and larger item
icons. Original fish/rod statistics, environments and fishing controls remain.

## Delivered

- **Cennejay Ray**: a new global Secret fish, inspired by the requested name.
  Fixed **0.12% chance per eligible bite**, with Any bait/season/time/weather.
- **Brep ni Raffy**: an underwear item in the new **Trash** rarity. Fixed
  **0.50% chance per eligible bite**, also with Any preferences. It has an easy
  ordinary reel, uses one catch slot, and sells for a small kg-based amount.
- Both are eligible at every legal fishing spot across all five islands and
  the active Abyss shore. Rod capacity and equipped-rod gates still apply.
  Neither can be boosted by bait, luck, conditions or collection pity.
- Their Index entries do not exist until caught. After discovery they appear
  as optional global finds when browsing unlocked islands. Neither contributes
  to any island's required collection or unlock: required totals stay
  9/10/11/12/13 plus the final boss, **56 required fish** altogether.
- Optional catches each own a disjoint fixed interval in bite selection. The
  existing five regional secrets retain their 0.12% odds, and actual boss bite
  odds remain unchanged. Ordinary fish use the remaining probability mass.
- Cennejay uses existing secret shimmer/exclamation/chimes. Trash has its own
  catch cue, reusing the softened `reel_success` asset; the library remains at
  56 audio files with seven distinct rarity catch cues.
- New-fish, secret and trash popups no longer display an inventory count such
  as 1/30. Capacity remains visible inside the actual inventory.
- The hotbar now has **32×32 square slots** and larger item sprites: rods and
  equipment fit 20×20; catches fit 26×16. Keyboard labels have their own upper
  strip. Inventory text/bait text and depletion notices have separate bounds.
- The expanded fish inventory has **30×30 cells**, retaining its 30-item layout,
  backtick shortcut, mouse/arrow selection and legacy overflow paging. Bag,
  Index and merchant row icons fit up to 34×24 with text shifted to leave space.
- Colored Backpack/Index icons preserve the recognizable native silhouettes.
  All item display variants crop transparent canvas margins and are cached with
  nearest-neighbor scaling. For example, the Sardine's visible hotbar image grew
  from **15×7 to 26×12**, and Brep ni Raffy from **11×7 to 26×16**.
- While the expanded inventory is open, the underlying status HUD is hidden so
  the pane does not slice through island/menu text. World time remains paused.

## Executed checks

- **255 tests passed** after the catalog, popup and icon updates. After the final
  inventory HUD cleanup, the 40 affected equipment/readability/catch/capacity/
  global-catch checks passed again. Full report: `artifacts/item-icons/tests.txt`.
- Five new global-catch tests cover eligibility at every legal spot in all six
  regions, exact selection/probabilities, bait use, weight bounds, normal hooks,
  save/reload/selling, no duplicate awards, pity preservation, inventory capacity,
  discovered-only optional rows and progression without either global catch.
- Explicit rare-roll fixtures landed **both catches in all six regions** using
  the original vertical reel with normal seeded turns. **12 catches landed**,
  saved and appeared in the optional Index; completion/pity stayed unchanged.
  These fixtures choose the rare bite for QA; production odds are never raised.
  60 native captures and results: `artifacts/global-catches/engine/`.
- A fresh scripted adventure reached Victory, bought rods in order, hooked all
  bosses by fishing, exercised final-boss escape/re-hook and revisited Balaring.
  Evidence: `artifacts/global-catches/playthrough/`. Progress was earned using
  actual rules and input; gold, discoveries and victories were not granted.
- The regional/secret preview check passed with six secrets and the same
  56 required species: `artifacts/item-icons/engine/`.
- Native equipment/inventory and Bag/HUD checks passed saved gear, stowed-rod
  casting gates, visible held rods, mouse/keyboard selection, paging, pause,
  weather/season details and actual fishing. Screens were visually inspected
  for clipped text, key/icon overlap, margins and item readability. Evidence:
  `artifacts/item-icons/equipment/` and `artifacts/item-icons/bag-hud/`.
- Decode audit: **1,076 asset PNGs**, 55 preview PNGs and **56 audio files**;
  all **1,213 references** passed with zero errors. Five existing stall-merchant
  anchor notes remain intentional. Report: `artifacts/item-icons/assets.json`.
- Resume, reward, scaling and frame checks passed. Regional p95 update/render
  ranged from **2.88–3.22 ms**; reel p95 was **3.30 ms**, within the 16.67 ms
  60 FPS budget in local headless testing. Evidence: `artifacts/item-icons/release/`.
- Original user save SHA-256 is unchanged and it loads successfully. Evidence:
  `artifacts/item-icons/user-save-integrity.json`. All gameplay QA used temp saves.

Automated pilots/benchmarks do not replace human difficulty and audio listening
checks, or guarantee performance on other hardware.

## Art, prompts and rebuilds

The two new catch designs used **OpenAI built-in image_gen, generate mode**.
The two improved UI icons used **built-in image_gen, edit mode**, referencing
the original Backpack/Book icons. All outputs have transparent backgrounds and
were copied into the workspace. Python/Pygame fitted the native sizes, hard alpha
and original FIH palette with nearest-neighbor scaling. Original assets remain.

| Assets | Native files / manifest | Full prompts and source PNGs |
| --- | --- | --- |
| Cennejay Ray and Brep ni Raffy | `assets/fish/global/`, `global_catch_manifest.json` | `artwork/source/global_catches/generated_sources.json` and siblings |
| Enhanced Bag and Index | `assets/ui/icons/backpack_v2.png`, `book_v2.png`, `inventory_icons_manifest.json` | `artwork/source/inventory_icons/generated_sources.json` and siblings |

The global catch sprites are **32×16 RGBA**; UI icons are **16×16 RGBA**. Existing
rods and other fish are displayed larger without redrawing their source sprites.
Rebuild with `tools/build_global_catches.py` and `tools/build_inventory_icons.py`.
The main fish-expansion builder preserves global profiles when rebuilding.
Attribution: `CREDITS_global_catches_and_icons.txt` and `CREDITS_MASTER.txt`.

No runtime dependency beyond Python/Pygame was introduced.
