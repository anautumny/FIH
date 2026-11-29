# FIH implementation roadmap

This eight-phase structure follows the user's revised development plan. It
supersedes the earlier five-phase numbering. Later user-approved fishing,
boss-loss and island-unlock changes are recorded in follow-up validation.

All eight phases are implemented. Balaring was completed and verified at Phase 5
before the remaining regions were integrated. See `REMAINING_PHASES_VALIDATION.md`
for sequential execution evidence and the limits of scripted playtesting.

| Phase | Scope | Current status |
| --- | --- | --- |
| 1 | Foundation | Implemented and tested |
| 2 | World and Player | Implemented; automated/native-window acceptance checks passed |
| 3 | Fishing | Implemented; captures/escapes, bait, capacity and time verified |
| 4 | Economy | Implemented; inventory, purchases, sales and rollback verified |
| 5 | Progression | Implemented; full Balaring loop, loss/re-fishing and island choices verified |
| 6 | Remaining Regions | Implemented; all five indices/bosses and revisits verified |
| 7 | Final Boss | Implemented; two phases, Victory and one-time reward verified |
| 8 | Polish | Completed; UI review, cache/audio/save checks and native benchmarks recorded |

The sections below retain each phase's scope and acceptance criteria. Validation
uses real application code with scripted input, not human playtesting; audio
quality and human difficulty remain practical review items.

## Phase 1 — Foundation

Application architecture, asset manager, settings, game states and main menu.

- One `main.py`, modular `fih` package and explicit state lifecycle.
- Central configuration, delta-time loop, 60 FPS target, 480×270 canvas,
  1440×810 default window, nearest-neighbor integer scaling and letterboxing.
- Root-relative cached images, animations, transforms, fonts and JSON.
- Dynamic main menu, reusable UI components, controls, credits and pause states.

Acceptance: application launches, menu navigation and state transitions work,
assets resolve independently of working directory, and no resources reload every
frame. Existing foundation tests and rendered-screen checks cover these paths.

## Phase 2 — World and Player

Character selection, Balaring Harbor, movement, animations and camera.

- Boy/girl selection with identical mechanics.
- V3 Harbor map, layered rendering, animated water/NPCs and NPC interactions.
- Idle/walk animations, correct foot anchoring, collision boundaries and a
  horizontal following camera. Preserve separate rod rendering for fishing.
- Confirm HUD spacing and that pause/dialogue prevent conflicting world input.

Acceptance: review both characters walking in both directions, idle/blink cycles,
camera limits, map layers and NPC anchors in the actual application. These paths
passed the scripted native-window checks and representative screenshot review;
see `PHASE2_VALIDATION.md` for executed checks and their limits. Phases 3–8 were
then implemented sequentially, as recorded in the remaining-phases validation log.

## Phase 3 — Fishing

Weighted RNG, bait modifiers, rod capacity and vertical reeling.

- Reuse `fishing_rules.roll_bite` with region, spot, time, rod capacity/luck,
  optional bait, preferred-bait ×3 weight and successful-catch pity tracking.
- Add continuous day/night and free time skip to support time eligibility.
- Integrate cast/shake/bite/hook/reel/success/escape states, existing character
  animations, separate rod art, rarity alerts and fishing sound effects.
- Reuse `Reeling` and one compact V4 `VerticalPanel` beside the character;
  hold Space to rise, release to fall, one capture meter and percentage.
- Record individual catch weights; consume optional bait once on bite. Bait
  purchasing/equipment UI belongs to Phase 4. No bait remains a valid choice.
- Exclude trophies and overweight fish from regular inventory catches. Eligible
  legendary bites now open boss fights after hooking (see follow-up validation);
  generated regular weights
  must stay within species limits and equipped capacity.

Acceptance: execute successful captures and escapes in the actual app; test
capacity, RNG normalization, spot/time filters, bait, pity and input isolation.

## Phase 4 — Economy

Inventory, fish selling, rod purchases and bait management.

- Captured-fish inventory with individual weights/values, owned rods and equipment.
- Seven-slot rods/fish hotbar and a scrolling full inventory.
- NPC rod shop and fish merchant; retain all existing prices and five rod stats.
- Separate bait purchase/equipment screen, quantities and availability gates;
  bait stays out of the inventory and hotbar.
- Save transactions using the existing persistence infrastructure. Selling
  removes catch records while preserving permanent species discoveries.

Acceptance: buy/equip rods and bait, fish with and without bait, sell catches,
verify exact gold/quantity changes and reject unaffordable or invalid transactions.

## Phase 5 — Progression

Fish index, Ancient Catfish, save system and level unlocking.

- Six-entry regional index: sprites/silhouettes, catch counts, rarity, weight,
  bait, capacity, spot/time hints and completion progress.
- Adapt `boss_rules.Encounter` to equipped rod control/resilience and database
  maxima/reward fields. Enforce five regular discoveries, Harbor Master Rod,
  legendary-pier location, capacity/time and uncaptured-boss requirements.
- Ancient Catfish water-drop attacks alternate with vertical reeling. Display
  resistance and line durability. A lost encounter returns to fishing and requires
  a new legendary bite, preserving permanent progress.
- One-time trophy/reward, Congratulations popup with Proceed/Stay and Banago unlock only after
  all six Balaring discoveries. Previously unlocked regions remain revisitable.
- Complete save integration across captures, commerce, equipment, discoveries,
  bosses, day/time and region transitions; retain corruption/atomic-write handling.

Acceptance: complete the entire Balaring loop with real purchases in the app;
save/reload every system, lose a boss and re-fish it, prevent duplicate boss
rewards, and verify Banago stays locked until the full regional index is complete.

## Phase 6 — Remaining Regions

Banago, Sipalay, Patag and Mambulac, including unique mechanics.

- Integrate existing registry/maps, regional fish, shops, gates and revisits.
- Banago: regular/reef spots and Coral Guardian safe-grid attacks.
- Sipalay: day/night catches and Moonlight Jellyfish expanding rings.
- Patag: Thunder Eel blue-stop/orange-move attacks.
- Mambulac: night-only Void Angler and Phantom Shark telegraphed charge lanes.
- Reuse the verified fishing/economy/progression systems for each six-entry index.

Acceptance: complete each regional loop in sequence, verify every unique attack,
spot/time requirement and unlock, and revisit prior regions with progress intact.

## Phase 7 — Final Boss

Abyssal Serpent, two phases, re-fishing after loss and Victory.

- Require five completed regional indices and Abyssal Rod to enter The Abyss.
- Combine prior mechanics across two distinct phases; show resistance and line
  durability, with phase two starting at 50% resistance.
- Require a fresh Serpent bite after a lost encounter.
- Victory screen, one-time Leviathan Rod reward and persistent final completion.

Acceptance: execute the phase transition, capture, loss and a fresh hooked encounter in the app;
verify entry gates, saved completion and exactly one Leviathan reward.

## Phase 8 — Polish

Audio, UI readability, bug fixing, optimization and balancing.

- Finish regional/night/boss/final/victory music, ambience and event effects;
  retain caching, silent fallback and music changes on state entry.
- Review every screen for long text, clipping, overlap, selection/lock states,
  scrolling, native resolution and resized nearest-neighbor display.
- Profile movement/rendering and cache use against the 60 FPS target.
- Complete new-save and resumed-save playthroughs; review actual catch/economy
  balance before changing any database prices or statistics.

Acceptance: fix outstanding bugs and document executed tests, visual/audio review,
performance measurements and any evidence-backed balance changes. Functional
audio and readable UI are checked during earlier phases too, not deferred here.

## Reuse / adapt / create

| Existing source | Decision |
| --- | --- |
| `assets/`, manifests, `data/*.json`, credits | Preserve; use current V3 environments and V4 UI/reeling |
| `vertical_reeling.py`, `fishing_rules.py` | Reuse pure logic in Phase 3; retain legacy helper only for compatibility |
| `vertical_ui.py`, `hud_v4.py` | Reuse V4 layout; inject shared caches/fonts and real state when integrating |
| `ui_components.py` | Reuse nine-slice/text/buttons with shared image cache |
| `audio_manager.py` | Reuse; add safe silent mode for unavailable hardware |
| `boss_rules.py` | Reuse geometry and battle structure; adapt stats/fields in Phase 5 and extend through Phases 6–7 |
| `ui_navigation.py` | Reuse selection logic; production unlocks must derive from verified completion |
| `preview*.py`, `previews/` | Keep historical/reference tools; never import scripts that run loops at import |
| No integrated equivalents | Create app/state/assets/save/UI/world foundation, then gameplay/economy/progression systems |

Every phase runs `python -m unittest discover -v`, relevant asset checks and the
actual Pygame app where available. Record what executed; do not infer playtesting
or balance from successful rendering or success-only simulations.
