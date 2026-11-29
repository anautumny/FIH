# FIH — Fish, Index, Hunt

The complete eight-phase implementation starts from `main.py`. It includes the
five progressive regions, 63 catch types (56 required fish, six secrets and one Trash item), all six bosses, all 16 rods and 14
baits, the approved vertical fishing mechanic, economy, collection and persistent
progress. Existing V3 environments and V4 UI artwork are preserved.

## Run on this Windows workspace

A tested Python 3.12.10 runtime and Pygame 2.6.1 are already present in `.runtime/`:

**Double-click `launch.cmd`**, or run:

```powershell
.\.runtime\python.exe main.py
```

Alternatively run `powershell -ExecutionPolicy Bypass -File .\launch.ps1`. The launcher
prefers `.venv`, then `.runtime`, then a `python` executable on PATH. Use
`-NoAudio` for silent playback. Launching from another working directory is safe.

## Standard installation on another computer

For a standalone Windows build, run `dist/FIH.exe` or rebuild with
`build-exe.cmd`. Python is bundled in the executable; players do not need a
separate installation. See [Windows executable/icon guide](docs/WINDOWS_BUILD.md)
for build dependencies and its separate persistent save location.

With Python 3.12 installed:

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe main.py
```

On other platforms use the equivalent virtual environment Python path. Python
and Pygame are the only runtime dependencies. `.runtime/` is a local testing
installation, ignored by Git; it is not needed when a normal environment works.

## Available now

- Dynamic main menu, Continue shown only for a valid save, new-adventure confirmation,
  boy/girl selection, three help pages, saved sound controls and attribution.
  The main menu uses a calm water backdrop matching your computer's local hour
  (morning, afternoon, sunset or night), title and text-only actions with a
  gold keyboard/mouse focus indicator. First play starts with New Adventure;
  character selection uses the same backdrop before entering the regional world.
  Unreadable saves show a compact notice and retain their original file. Action
  confirmations require a fresh keypress; held navigation and reeling still work.
- Islands is available on the main menu and in-game Menu/Esc pause screen.
  Existing island artwork forms a dotted sea route, with your character marking
  the current island and a gold outline highlighting the destination you select.
  Select an unlocked destination to continue that adventure there; locked
  destinations remain ???. First play offers Balaring Harbor, then angler
  selection. M opens the same selector while exploring. Travel stays unavailable
  during an active fishing/boss encounter until you return to the shore.
- Larger, high-contrast lettering, spaced dialogue, visible shop action buttons,
  mouse-wheel detail scrolling and F1 quick help. Compact hotbar keys and icons
  have separate space; its slots and plain inventory text support mouse clicks.
  Background-free status and catch text sit above the character.
- Native Spleen pixel fonts use compact 8-pixel world/inventory prompts,
  12-pixel details, 16-pixel menus/names and 24-pixel headings. Text keeps solid pixel edges
  and full outlines over scenery; font credits/license are bundled locally.
  Bait and the Inventory shortcut use a smaller native 6-pixel font with tight
  spacing above the hotbar.
- All five original regional environments, animated water/NPCs and full character
  poses with detached rods, movement bounds, following camera and pause.
- Environmental detail follows the saved season, weather and time: fresh spring
  growth, summer greens, autumn foliage, cooler winter vegetation and Patag frost;
  rain darkens materials and adds puddles/ripples, while fog drifts across the scene.
  Evening windows, lanterns and crystals glow above the existing night lighting.
  Existing flowers, crates and barrels enrich the villages. Balaring's rod shop
  has a native-resolution detail pass that retains its original palette and shape.
- Each island also has curated local details using the existing pixel sprites:
  fishing racks/baskets/lifebuoys in Balaring, cargo and shells in Banago, moon
  flowers and lily patches in Sipalay, ferns and crystal beds in Patag, broken
  pillars and dead trees in Mambulac, and crystals/seaweed in the Abyss.
  Original graphics and movement/fishing spaces remain preserved.
- Native layered environments now use slower parallax for distant mountains,
  regional silhouettes and clouds. Surface-aware roots, moss, stones, soil bands
  and shoreline edges enrich the existing terrain. Plants root only in earth;
  docks use braces/joints and fishing equipment. Decorative boats have clear
  hull space, mooring ropes, gentle bobbing and ripples. Water has restrained
  object/light reflections, foam, fish silhouettes and foreground reef detail.
  Vegetation, waterfalls and lantern light animate using cached native art.
  Region identity, movement/fishing bounds, character designs and V4 UI remain.
- Near trunks, lamps, gazebo posts and shore boulders correctly cover actors
  walking behind them. Waterfall cliffs sit behind the bridge and flow into the
  river; compact signs and spaced lamps avoid overlapping street furniture.
  Lantern glows follow their actual light source and reflect on water at night.
- Village entrances and piers now have less repeated decoration and smaller
  grass tufts. Lifebuoys attach to rails, lilies and buoys sit at the waterline,
  and submerged limestone/ruin feet reach the seabed. Water effects stay off
  solid bridge columns. Guides remain visible past nearby scenery.
- New adventures arrive empty-handed. Press 1 to hold/stow the owned starting
  rod before fishing. Merely opening and closing the Bag keeps it stowed.
- F cast, Q/W/E/R shake, rarity alerts, Space hook and hold/release vertical reeling. RNG uses
  actual region/spot/time, rod capacity/luck, bait, preferred bait and pity.
- Before the bite, press the one shown Q/W/E/R letter or click its keycap above
  your angler as the shrinking circle meets the target. The letter prompt is
  circular, and each new letter randomizes when its ring reaches the target.
  Perfect timing earns twice
  the progress of Good timing; Early/Late earns half. Lure speed and bait reduce
  required work more strongly and without five-point lure buckets. With Perfect
  taps and no bait: Wooden needs 8, Copper 6, Harbor Master 5 and Abyssal 2.
  One attempt is allowed per beat. Wrong letters keep progress and there is no
  idle timer that produces a bite. Bait is spent once a fish actually bites.
- F pulls an empty line back during casting or shaking with a short retrieval
  animation, preserving bait. Once a fish bites, F is ignored throughout hooking
  and reeling, including Ready. Esc continues to pause fishing.
- Reel fish turns and bar acceleration ease into motion. Above-player/inventory captions use a smaller
  crisp font; menu text retains its readable size.
- Every reel begins with a one-second centered Ready pause. Each fish has its own
  catch-progress penalty; resilience calms movement and reduces
  progress loss, while control enlarges the green bar.
  Vertical text beside the existing bar shows a penalty only when that fish has
  one. Nine species have none, including Sardine, Anchovy and Coral Jellyfish.
  Examples: Silver Carp -15%, Golden Koi -18%, Red Snapper -28%. Values are authored
  for individual fish rather than assigned to an entire rarity. Rarer fish retain
  more frequent turns, with speed tuned separately from turn cadence.
- Successful catches have distinct Common/Uncommon/Rare/Epic/Legendary cues.
  Sound menu: T previews each rarity; catch playback briefly lowers music.
- Bosses bite while fishing in legendary waters once their requirements are met.
  Preferred bait raises their bite odds; hooking the gold alert opens the fight.
  Balaring's boss waters are at the far-right legendary pier, beyond the regular
  Harbor Pier. A ready player on a regular spot sees a direction hint.
- Landing a fish lifts its existing sprite toward the rod and immediately shows
  one small line under Menu: name, fish picture, kg, rarity and that cast's bite
  percentage, without field labels. Repeat
  catches return automatically after the pull animation and leave this text for
  seven seconds. Only first discoveries open a compact New fish / New to bestiary
  popup; the summary remains separate above it.
- Continuous day/night with free T skip; regional/night music and ambience.
- A full day lasts 30 active real minutes, with Predawn, Morning, Day, Afternoon,
  Sunset and Night blending through the existing skies. N advances to the next
  phase; T still switches day/night to try different time preferences.
- Clear, Raining, Cloudy, Storming, Thunder and Foggy weather changes gradually
  across the five shores. Moving cloud cover, rain/ripples, wind streaks,
  occasional soft lightning and layered fog give each condition its own effect.
  All precipitation wets existing materials; winter Patag also has sleet.
  Spring, Summer, Autumn/Fall and Winter rotate every five game days (20-day year).
  Seasons affect weather probabilities; Patag has more fog. Season, time, weather
  and bait preferences add stacking catch bonuses without blocking other catches.
  The Abyss stays visually night and calm, while the global calendar still applies.
- Softer music and waves, with separate Master, Music, Ambience/waves and Effects
  controls in Sound. Up/Down selects a row, Left/Right adjusts; Space mutes.
  Settings are saved beside the adventure in `saves/sound-settings.json`.
- Separate Equipment Bag for owned rods/bait and an expandable caught-fish
  inventory, plus rod/bait merchants and
  individual/sell-all fish transactions. Permanent discoveries survive sales.
- Rod purchases follow each island's tier order. Buy the first local shop rod
  before the second, and own both before buying the third. Locked rows name the
  missing prerequisite; keyboard/mouse purchases use the same checks. Shop rod
  prices are doubled for a slower upgrade pace. Fish values now increase with
  each catch's once-rolled kg; bait costs and boss rewards remain. Existing gold
  and owned rods carry over without a reset.
- Smaller 6-pixel background-free text above the Inventory shortcut shows equipped bait
  and its remaining count, and disappears when no bait is equipped. Using the
  last bait shows a compact one-line popup for four seconds without interrupting
  hooking, reeling or a boss encounter.
- The fish inventory stores 30 fish, one space per catch. Its header, discovery popup
  and the fish merchant show usage. Full storage blocks casting before bait is spent;
  sell catches to free space. Rods, bait and index trophies use no fish spaces.
  Older saves with more than 30 fish retain every catch until sold.
- Uncaught fish show silhouettes and short discovery clues, with exact bait,
  time, season, weather and weight hidden. Captured species reveal their full
  details permanently, including after selling. Locked islands stay ???.
- Fish index opens on Current island. All islands lists unlocked names and hides
  locked islands behind ???, including their fish, artwork and hints. Select an
  unlocked island and press Enter or Open index to browse without travelling.
- Ancient Catfish droplets, Coral Guardian safe tiles, Moonlight Jellyfish rings,
  Thunder Eel blue-stop/orange-move, Phantom Shark charges and a two-phase Serpent.
- Resistance/line durability in boss battles. A broken line returns you to
  fishing; hook the boss again for another encounter. Permanent progress stays.
- Boss attacks use random layouts: droplets, coral safe routes, ring origins,
  electric stop/move cues and charge lanes vary. The Serpent chooses phase-one
  attacks and shuffles all three phase-two mechanics, with limits on repetition.
  Warning cues stay consistent with collisions and coral tiles remain reachable.
- A completed regional index opens Congratulations / New island unlocked with
  Proceed and Stay here buttons. The unlock is saved before this choice; M opens
  the Sea Chart for a later visit. Victory grants one Leviathan Rod.
- Seven square hotbar slots: equipped rod in 1, Equipment Bag in 2, Fish Index in
  3 and recent catches in 4–7. Slot 1 stays empty without an equipped rod. Press 1
  to toggle holding/stowing the rod; only a held rod can cast. Bag, index and
  inventory shortcuts preserve the held item, so opening them needs no reselect.
  The location/level/index card is smaller, with compact readable lettering.
- Backtick (`) or the small Inventory text expands a 30-slot fish grid upward
  from the hotbar. Arrows/click inspect name, rarity, weight and value. Esc or
  backtick closes it. Legacy saves above 30 can browse extra pages without loss.
  F, the star button or right-clicking a catch toggles a saved favorite. Gold
  stars mark favorite catches in the inventory, hotbar and merchant list.
  Enter or Hold closes the inventory and visibly carries the selected catch;
  recent catches can also be held with 4–7. Select the held catch again to stow
  it, or press 1 to return to the equipped rod before fishing.
- Sell All opens a confirmation showing the eligible count, favorites kept,
  exact gold payout and resulting balance. Cancel/Esc leaves everything intact.
  Favorite catches are excluded from Sell All. You can still explicitly sell
  one selected favorite through Sell fish. Selling preserves discoveries.
- The top-center Menu button opens pause/settings; day and gold appear at the
  top right without a background. Bottom-right season/weather/time icons reveal
  live details on hover/click. H cycles clock, weather, season and hidden details.
  These status controls form a compact row of bare icons, with no button backgrounds.
  Time uses the existing sun/moon art; weather has six separate symbols, including
  a clear-sky sparkle/horizon glyph. Seasons use flower, palm, autumn tree and snowflake,
  with a next-season countdown in game time inside its tooltip. Seasonal
  counters and shake hit counters are hidden for a cleaner view.
- 2 (or I) opens the Equipment Bag. Tab switches Rods/Bait and Enter equips an
  owned item. The Bag offers Equip and Back; use 1 to hold/stow the rod.
  A newly equipped rod saves immediately,
  becomes active in slot 1 and appears on the character; 1 selects it again later.
- JSON save/load, starter equipment, corruption preservation, validation,
  atomic writes and safe handling of write failure. New adventures save on entry;
  catches, purchases, sales, equipment, skips, bosses, transitions and exit save
  progress. Completed regions remain revisitable.

## First adventure

Choose New Adventure and an angler. Walk right to the Harbor pier with your rod
held, then press F. If the rod is stowed, press 1 to hold it first.
Complete the shown Q/W/E/R shake prompts, then press Space when the colored
exclamation mark appears. The bar and fish pause
in the middle for one second. Hold Space to raise the
green bar and release it to lower the bar; keep the fish inside until capture.
Sell catches at the fish merchant and purchase stronger rods at the rod merchant.
Use B for missing-species hints. To seek Balaring's boss, equip Harbor
Master Rod and cast with F at the legendary pier. Hook a gold bite alert to enter the
battle. Other fish can still bite there. Complete all nine required entries to unlock
Banago: choose Proceed in the congratulations popup, or Stay here and travel
later with M. The same progression leads through the five shores to The Abyss,
where casting and hooking a Serpent bite starts the final battle. Bait is optional
and consumed on an actual bite; empty Abyss casts keep the equipped bait.

Uncaught index entries give clues rather than exact preferences. After a catch,
the index reveals weight, preferred bait/season/time/weather and gear/spot details.
Bait shops name attracted species only once discovered. Matching bait multiplies
selection weight by 3, season by 2, time by 1.5 and weather by 1.5; all four stack
to 13.5x weight before rod/universal-bait luck. Nonmatching preferences add no
penalty, and original base weights remain. Final probabilities depend on the
eligible pool. Region, fishing spot, capacity and boss progression still apply.
Regional bosses can bite before regular discoveries are complete and can bite
again after capture. The required rod, capacity and fishing spot still apply.
The dock's generic "Legendary requirements" caption is removed; guides and
discovered Index entries still explain the gear and location rules.
Repeat victories increase the catch count; gold/equipment milestone rewards are
awarded once. An early boss trophy stays saved while you finish the index; the
last missing required fish triggers the island congratulations popup.
Boss catches now also appear in fish Inventory: one protected stack per boss,
with x2/x3 indicators for repeats. They can be held/favorited and keep their
permanent Index entry. They are labeled Trophy and skipped by Sell All.
Existing bosses are recovered on loading an older save; restart the game and
Continue to see them. Existing source and executable save locations stay separate.

Secrets and Trash can be caught with any owned/equipped rod at their existing
locations. Their fixed chances stay unchanged; weights fit the rod's maximum kg.
Very small secret specimens sell proportionally to weight. Escapes play a short
line snap, show "The fish got away!" and return automatically without a dialog.

Bait shops show only the stock available on their current island. Later bait
appears in the appropriate later shops: Squid from Level 2, Glow Worm from
Level 3 and Mystic Bait from Level 4. Insufficient gold keeps stock visible with
a clear cost message. Owned bait stays usable in your Bag on every island.

## Controls

| Key | Currently available action |
| --- | --- |
| Arrows / Enter, or mouse | Menu selection and confirmation |
| Left / Right | Choose character |
| A / D or Left / Right | Walk in the harbor |
| E | Talk to a nearby NPC |
| Left / Right + Enter in merchant dialogue | Choose rod shop, bait shop or selling |
| Up / Down, Page Up / Down, mouse wheel | Scroll overflowing NPC dialogue |
| M | Open/close island selection; also available through Menu > Islands |
| F | Cast while holding the rod; pull an empty line back before a bite |
| Q / W / E / R during shake | Time the shown letter as rings meet; keycap also accepts clicks |
| Space | Hook on bite; hold/release to control the vertical bar |
| 1 | Toggle holding/stowing the equipped rod; holding is required to cast |
| 2 / I | Equipment Bag: rods/bait; Tab switches category and Enter equips |
| 3 / B | Fish index; Tab switches Current island / All islands |
| Backtick (`) | Expand/close fish inventory; arrows or click inspect caught fish |
| F / star button / right-click in inventory | Toggle the selected catch's saved favorite |
| Enter / Hold in inventory | Hold or stow the selected catch and return to the world |
| T | Free day/night skip while exploring |
| N | Advance to the next time-of-day phase |
| H | Cycle clock/weather/season details, then hide; bottom-right icons accept hover/click |
| 4–7 | Hold/stow a recent catch; select 1 before casting |
| Enter in shops | Buy/equip selected rod, buy bait, or sell selected fish |
| Space / X / U in bait shop | Equip bait / buy five / remove bait |
| S at fish merchant | Review Sell All payout; favorites are kept; confirm to sell |
| Left / Right in Bag/index | Scroll the detail panel |
| Page Up/Down, Home/End in fish inventory | Browse catches, including legacy overflow pages |
| WASD / arrows during boss attacks | Move the hook |
| F, then Space on a legendary bite after a boss escape | Fish for a fresh encounter |
| Q in a boss encounter | Leave the encounter |
| Escape | Pause or close a screen |
| F1 | Open/close quick help, safely pausing the current activity |

Losing window focus pauses exploration and active fishing/battles. Menus isolate
input from the world. The default window is 1440×810, displaying
a 480×270 canvas. Resizing preserves integer nearest-neighbor scaling with
letterboxing. `--scale 1`, `2`, `3` or `4` chooses the initial window size.

## Saves and troubleshooting

Progress is stored at `saves/progress.json`, relative to this project. Use
`--save path/to/progress.json` for an isolated save. Missing saves start safely
with New Adventure. Invalid saves hide Continue and remain untouched until a
new adventure is created; then the old file is copied to a dated `.broken-*.json`
backup before replacement. Write failures keep the current adventure open.

Run `main.py --no-audio` if desired; unavailable audio hardware also falls back
to silence. A missing required image/data file produces a resource-specific error.
All runtime paths resolve from source location, not the current directory.

## Checks and project structure

```powershell
.\.runtime\python.exe -m unittest discover -v
.\.runtime\python.exe tools/audit_project.py --decode
.\.runtime\python.exe tools/smoke_test.py
.\.runtime\python.exe tools/smoke_test.py --visible --output artifacts/phase1-native
.\.runtime\python.exe tools/verify_world.py --visible --output artifacts/phase2-native
.\.runtime\python.exe tools/verify_game.py --visible --output artifacts/fishing-economy
.\.runtime\python.exe tools/verify_progression.py --visible --output artifacts/balaring
.\.runtime\python.exe tools/playthrough.py --visible --final --output artifacts/full-game
.\.runtime\python.exe tools/playthrough.py --visible --final --character girl --seed 733 --output artifacts/phase8-girl
.\.runtime\python.exe tools/verify_release.py --visible
.\.runtime\python.exe tools/verify_environment_art.py --output artifacts/environment-polish
.\.runtime\python.exe tools/profile_game.py --output artifacts/optimization/current
.\.runtime\python.exe tools/inspect_environment_depth.py --region level_01 --visible --output artifacts/environment-depth/balaring
```

| Files | Responsibility |
| --- | --- |
| `main.py`, `launch.ps1`, `launch.cmd` | Single CLI entry point and Windows convenience launchers |
| `fih/config.py`, `fih/app.py` | Paths/settings, display, clock, input dispatch, service ownership |
| `fih/assets.py`, `fih/data.py` | Cached resources and indexed original databases |
| `fih/state.py`, `fih/screens/` | State lifecycle and actual dynamic screens |
| `fih/world.py`, `fih/player.py` | Map layers, camera, player movement and cached animation |
| `fih/screens/dialogue.py` | Portrait dialogue with bounded scrolling |
| `fih/ui.py` | Cached fonts, wrapping, buttons and keyboard/mouse menus |
| `fih/save.py` | Versioned progress, validation and atomic persistence |
| `fih/fishing.py`, `fih/time.py` | Data-driven fishing lifecycle and continuous time |
| `fih/environment.py`, `fih/settings.py` | Gentle weather effects and atomic sound preferences |
| `fih/weather.py` | Six-weather labels, shared effect strengths and deterministic lightning |
| `fih/scenery.py` | Cached seasonal/wet/night material variants and regional details |
| `fih/environment_depth.py` | Tile-alpha surface checks, parallax, terrain detail, reflections and ambient animation |
| `fih/economy.py`, `fih/progression.py` | Validated transactions, boss gates, completion and rewards |
| `fih/screens/fishing.py`, `economy.py`, `index.py` | Dynamic fishing/inventory/shop/index UI |
| `fih/screens/boss.py`, `abyss.py` | Boss battle renderer, final encounter and Victory |
| `fishing_rules.py`, `vertical_reeling.py`, `boss_rules.py` | Reused pure gameplay foundations |
| `ui_components.py` | Original nine-slice helpers, now with optional shared-cache injection |
| `audio_manager.py` | Original audio helper, now with silent mode/fallback |
| `tests/test_foundation.py` | Foundation and integration tests |
| `tests/test_world_player.py` | Character animation, movement, layers, dialogue and overlay regression tests |
| `tests/test_gameplay.py` | Fishing, economy, progression, final rewards and save/input regressions |
| `tools/audit_project.py`, `tools/smoke_test.py` | Library validation and reproducible rendered-screen review |
| `tools/verify_world.py` | Scripted Phase 2 checks and screenshots for both characters |
| `tools/verify_game.py`, `verify_progression.py`, `playthrough.py`, `verify_release.py` | Actual-game scripted checks, full journeys, screenshots and native benchmarks |
| `docs/` | Original brief, audit, roadmap and executed validation results |

Existing artwork, fishing statistics and original preview scripts are retained.
Rod prices reflect the current ordered-upgrade economy; see `balance_report.json`.
See [the original project brief](docs/PROJECT_BRIEF.md),
[audit](docs/AUDIT.md), [foundation validation](docs/PHASE1_VALIDATION.md),
[world/player validation](docs/PHASE2_VALIDATION.md),
[Phases 3–8 validation](docs/REMAINING_PHASES_VALIDATION.md),
[architecture guide](docs/ARCHITECTURE.md),
and `CREDITS_MASTER.txt` for the retained asset attribution.

Before the fish expansion, 230 tests passed; all assets/audio decoded; fresh boy/seed-700
and girl/seed-733 playthroughs reached Victory and all original 31 discoveries. Native Windows
UI-free engine previews are in `artifacts/environment-depth/final/`, including
animated PNG walk-throughs. The normal game's UI remains visible. Captured
screens were inspected and update/render performance was measured. Tests use
scripted input; audible sound quality and human difficulty still need playtesting.

Sky-layer repair previews are in `artifacts/background-layer-fix/`: complete native
cloud/sun shapes, camera movement and sunset/night transitions across all regions.
The later arrangement pass is in `artifacts/scenery-cleanup/`, with 72 seasonal
engine views, six normal HUD captures, weather checks and walking previews.

Rendering optimization reuses the display viewport and batches water clipping.
Local headless benchmarks measured about 30% lower update/render time in most
gameplay scenes and 45% lower at 1080p; all ten before/after native and window
images matched exactly. Reports/profiles: `artifacts/optimization/`.

The overall bug/exploit audit adds guarded purchase/sale inputs, recoverable
corrupt-file handling and one save-error dialog per failure flow. End-to-end,
input-stress and error-recovery reports are in `artifacts/game-audit/`.

The RAFFISHING catalog expansion adds 25 unique regular fish and five unlisted
secrets. Required island indexes contain 9, 10, 11, 12 and 13 entries (including
each boss); the final boss brings the required total to 56. First secret catches
use a separate compact popup and become optional Index entries only after discovery.
They never count toward island completion. Bag and
Index rows, detail panels and controls have tighter, aligned spacing. Completed
legacy saves keep their earned islands without receiving unearned discoveries.
See [fish catalog](README_fish.md) and
[expansion validation](docs/FISH_EXPANSION_VALIDATION.md) for current checks and art credits.

The fishing presentation update uses a neutral tracking fish to avoid catch
spoilers, a cleaner reel, animated secret feedback, softer cached fishing audio
and melodic shake responses for Perfect/Good/Early/Late presses. Six new baits
bring stock to 14; new regular fish have matching preferences. Secrets have Any
preferences and an unboostable 0.12% chance per eligible bite. See
[current validation](docs/FISHING_FEEDBACK_VALIDATION.md).

Cennejay Ray is a global secret (fixed 0.12%); Brep ni Raffy is a global Trash
catch (fixed 0.50%). Both appear in the Index only after landing and remain
optional. Catch popups no longer show inventory capacity. Larger 32-pixel hotbar
slots, cropped item icons and 30-pixel inventory cells make equipment and fish
easier to recognize. Bag/Index list images are larger too, and colored Bag/Index
icons retain the native style. The 30-catch limit and existing controls remain.
See [latest validation](docs/GLOBAL_CATCHES_AND_ICONS_VALIDATION.md).

Favorite catches, Sell All review/payout and visible held fish are implemented
and verified. See [current feature validation](docs/FAVORITES_SALES_HOLDING_VALIDATION.md)
for controls, save compatibility, engine captures and the 265-test regression run.

The animation polish adds eased casting and bobber flight, rod sway, reeling
tension feedback, smoother catch/retrieval motion and held-fish movement using
the original sprites. Foreground occlusion and scenery clocks remain consistent
through fishing transitions. Both characters reached Victory in automated runs;
273 tests passed. See [animation validation and previews](docs/ANIMATION_POLISH_VALIDATION.md).

Current catch-flow validation covers anonymous regular/secret/boss reel styles,
any-rod secret/Trash catches with capped kg, early/repeat legendary encounters,
distinct soft rarity melodies and click-free escapes. All 282 tests passed;
see [catch-flow checks and previews](docs/CATCH_FLOW_VALIDATION.md).

Rarity accents now match across catch text, discovery popups, inventory cells,
hotbar strips, known Index/merchant rows and bite exclamations: white, green,
blue, purple, gold/yellow, pink and gray. Each rarity also has its own soft
instrument voice for bites and landings. See [rarity feedback previews](docs/RARITY_FEEDBACK_VALIDATION.md).
