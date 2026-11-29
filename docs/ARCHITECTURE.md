# FIH architecture and project-defense guide

## Individual catches, favorites and sales

Inventory catches remain individual dictionaries. Optional `favorite: true`
metadata is validated and saved per catch; missing flags in schema-1 saves mean
false. Identical species/weights can be favorited separately. Bulk sales skip
favorite catches, while explicit single-item sales remain available.

`Economy.sell_quote()` snapshots eligible count, exact kg-based proceeds,
protected count and an in-memory inventory fingerprint. `SellAllConfirmState`
shows the quote and balance before mutation; Cancel is the default. Confirmation
revalidates the quote before an atomic transaction. Save failures restore catch
contents and list membership in place, keeping UI/held-catch object references
valid. Duplicate callbacks and queued confirmation presses cannot sell twice.

`HarborState.held_catch` references one owned catch independently of recent
hotbar slots. It remaps by object identity after sales and clears if that catch
was sold. `Player` caches the existing item sprite in both directions and draws
it at the hand, with the existing walk bob, inside the normal actor rendering
layer. Foreground occlusion therefore applies to the carried item too. Holding
a catch stows the rod, and the existing held-rod cast gate remains authoritative.
No character assets, movement controls or fishing physics were replaced.

## Application and states

`main.py` parses launch options and constructs `GameApp`. The app owns the Pygame
display/clock, cached assets, data, audio, worlds, saves and `StateManager`.
Each frame computes delta time, handles input, updates the top state, renders to
480×270, then scales by an integer factor with nearest-neighbor sampling.

The state stack prevents conflicting input: exploration cannot move the player
while fishing, a shop, dialogue or pause is on top. Transparent overlays draw the
underlying scene; opaque boss/Victory states draw their dedicated scene. Lifecycle
hooks enter, suspend, resume, exit and prepare_save keep animation/audio and
pending awards consistent.
Action keys require fresh presses across state changes; keyboard repeats remain
available for navigation. Shops also reject repeated transaction shortcuts,
including S (navigation elsewhere, sell-all at the merchant). Continuous movement
and reeling still use the held-key polling path.

```mermaid
flowchart TD
    Menu[Main menu] --> Character[Character selection]
    Menu --> Continue[Validated JSON progress]
    Character --> World[Regional exploration]
    Continue --> World
    World --> Fishing[Casting / bite]
    Fishing --> Reel[Regular vertical reel]
    World --> NPC[Portrait dialogue]
    NPC --> Shops[Rod / bait / fish merchant]
    World --> Index[Fish index]
    World --> Chart[Sea Chart]
    Chart --> World
    Fishing -- Hook legendary bite --> Boss[Attacks alternating with vertical reels]
    Boss --> Unlock[Permanent trophy / region unlock]
    Unlock --> Chart
    Chart --> Abyss[Final fishing shore]
    Abyss --> Fishing
    Boss -- Serpent captured --> Victory[Victory / Leviathan Rod]
```

## Resources and rendering

`AssetManager` anchors paths to source location, validates they remain inside the
project and caches canonical keys, original images, scaled/flipped variants,
animation tuples, fonts and JSON. UI nine-slices cache assembled panels by size.
Presentation scales directly into a cached view of the display surface, avoiding
a window-sized temporary and a second full-frame copy. Only letterbox borders
are cleared. A resize releases the old view and rebuilds the geometry; explicitly
undersized initial windows use a reusable scaled buffer to preserve cropping.
Sampling remains nearest-neighbor and the native canvas stays 480 x 270.
Rod rotations/reflections and reel icons/bar textures/percentage labels are
cached. `AudioManager` caches effects and changes streamed music on transitions,
not every frame. Missing audio hardware has a silent fallback.

Audio category defaults are Music .45, Ambience .30 and Effects .80, under a
Master gain of 1. Ocean waves receive a .45 trim and waterfall .60. Ambience gain
lives on the cached sound; its reserved channel fades from zero to unity. This
avoids SDL's fade restoring a loud channel target, and avoids multiplying the
same gain twice. Catch playback retains its reserved channel/music ducking.
`SoundSettings` atomically stores independent preferences beside the adventure;
bad files use soft defaults and never alter progression data.

The V3 map JSON format specifies sky/water/tiles, props, NPC anchors, movement
bounds and fishing zones. `HarborWorld` accepts any registry level despite its
historical name; it draws back props, NPCs, stall counters, then the player on
the walkway in front. Lighting/weather follow the player. Player positions
are feet, with 32×32 movement and 48×48 fishing anchors from the manifests. Rod
sprites rotate around their own grip and the line begins at the rendered tip.

`SceneryArt` augments those same map layers with cached native-size material
variants. Spring/summer/autumn/winter foliage, four wetness levels and five
night-light levels derive from the existing saved clock/blends. Sources and their
alpha masks remain unchanged; buildings warm their window glass at night. The
Balaring rod-shop variant uses a separately saved polished sprite normalized to
the original canvas, palette and exact alpha mask by `prepare_environment_art.py`.
The generated source and exact prompt are retained in `artwork/ART_POLISH_NOTES.txt`.
Other details reuse existing flowers, crates, barrels and regional props.

`data/island_details.json` adds curated native-size placements for each island,
using only existing regional/shared PNGs. `SceneryArt` loads these once and draws
them in a back layer before the original props, or a ground layer after them;
NPCs, stall counters and player keep their established ordering. These additions
have no collisions, interaction targets or progression effects. Registered detail
sprites receive the existing seasonal/wet material treatment; moon flowers and
crystal patches contribute subtle night lights. Source PNGs remain intact;
the later depth pass corrects placements in these maps while preserving NPC,
spawn, walk and exact fishing-zone fields against saved source snapshots.

`environment_depth` metadata references native backgrounds separated from the
existing sky artwork: celestial sky stays fixed, clouds drift, and far/mid/near
silhouettes scroll at .12/.23/.36 of the main camera speed. Landmark facets and
tree trunks stay grouped. Cached mirrored strips close scrolling seams. Landscape
geometry stays fixed across phase palettes, allowing fast cached color fades;
clouds use premultiplied RGBA fades. Neither path resamples pixel shapes.
The builder restores complete native sun/cloud copies from the unobscured port
sky before applying mountain occlusion. Small terrain accents stay with the
landscape, and hidden mountain bases are filled before independent scrolling;
flattened-source cutouts cannot become floating sky shards. The fixed Abyss
ruin backdrop keeps its original separation.
No whole generated scene substitutes for modular world rendering.

`SurfaceMap` derives land/solid/water masks from actual tile alpha. Narrow support
columns no longer mark an entire water cell dry. `EnvironmentDepth` builds and
caches 128-pixel terrain-detail strips, masked to earth; grass-edge strips also
require soil. Roots, moss, soil bands and pebbles never stamp onto dock planks.
Shore corner variants preserve the walk plane. Placements are repaired using
opaque sprite footprints, with palms moved onto soil and unsupported/doubled
plants removed. Boat columns are cleared below hulls; dock surfaces stay intact.
Decorative boats bob one pixel and connect to mooring posts with ropes.

Small ground props come from the explicit map/detail lists; the renderer does not
stamp duplicate boxes beside every shop. Native grass tufts replace tall reeds
at village entrances. Lifebuoys mount on railings and floating plants/buoys follow
the waterline. Interactive NPC heads have clearance from declared near occluders;
the remaining near trees, posts and rocks still cover actors correctly.
Submerged limestone and arch foundations reuse their original sprites, continue
to the seabed, and exclude solid tile pixels before being cached. Their underwater
palette is muted without resampling. Foam, wakes and glints clip each pixel to
the water mask, including gaps around bridge columns.
Water glints draw native lines into their existing effect layer and multiply it
by a cached RGBA water mask in SDL, replacing Python per-pixel queries. Each loaded
world owns one mask (about 6.2 MiB total if all six worlds are loaded). The mask
uses the same tile-alpha geometry as the original per-pixel path.

World rendering orders celestial sky/clouds/distant landscapes, connected waterfall
cliffs in a world-space landscape layer, tiles and terrain
details/shadows/braces, water shimmer/reflections/ambient life, back props,
ground details/boats, NPCs, counters and player, then explicit near occluders
(trunks, lamps, gazebo posts and boulders) and underwater foreground decorations.
Global lighting, local glows, water-clipped night light reflections and weather
follow. Counters remain behind the near walk lane, while declared occluders
correctly cover actor pixels. Object reflections, small shoreline foam,
waterfall frames, swaying plant frames, birds and fish silhouettes use the saved
effect clock and visible-object culling. All PNGs/animation clips are cached.
The HUD and fishing UI draw afterward. Water-cell lookup keeps rain ripples on
water and ground puddles/frost off water. Particle placement uses a private
regional seed; motion uses saved effect time, preserving pause and fish RNG.
Variants/glows are cached and overlay surfaces reused without per-frame loading.
The Abyss retains its fixed night scene without terrestrial seasonal effects.

`tools/build_environment_depth.py` uses only Python/Pygame and existing palettes
to create reusable transparent native PNGs and frames under each region's
`depth/` folder. It rebuilds maps from `artwork/source/maps_before_depth/` snapshots;
it is a development tool, never called by the game. The manifest records source
maps, assets, placement repairs and preserved gameplay fields. UI-free inspection
uses the actual GameApp/HarborWorld/player update path with temporary unsaved
profiles; `inspect_environment_depth.py` emits PNG views and a stdlib-encoded
animated PNG. It does not add a UI toggle or alter production controls.

The exploration HUD retains the location/index plate, with a top-center Menu
button and background-free day/gold at the top right. Cached season/weather/time glyphs
draw directly over the scene without slot/button backgrounds. Three contiguous
20-pixel hover/click targets form a 60-pixel row at the bottom right, with four
pixels between the visible 16-pixel symbols. Hover/click or H opens one compact detail tooltip at a
time, including live phase/next-weather-roll timers and a next-season countdown
labelled in game time. H cycles clock, weather, season and hidden states. The
season uses bare flower/palm/autumn-tree/snowflake glyphs; time uses the existing
sun during morning/day/afternoon/sunset and moon during predawn/night. Both update from the
saved day in every region, including the fixed-night Abyss. Tooltip placement clears
the reel and hotbar; modal/terminal screens suppress it. The Bag shortcut reuses
the backpack icon. The seasonal day fraction and shake hit counter are hidden.
Weather always uses its own glyph. Clear weather never aliases the sun or moon,
including at night; the clear-air sparkle/horizon symbol remains separate.
The Inventory shortcut sits below a separate 6-pixel outlined bait name/count,
using the same 6-pixel strike and tight two-pixel separation between its hitbox,
the bait label and the square hotbar. The bait label reads live equipped stock
and disappears when bait is unequipped or depleted. A bite event starts one
four-second shore-owned depletion notification; it is drawn beside the hotbar,
or compactly below the boss header, using a single 8-pixel text line in a small
V4 panel. Harbor/Fishing/Boss updates age it only while
active, so pause/help freeze it. It never pushes a state or intercepts input,
changes bait selection, or changes the approved vertical reeling mechanics.

## Time, weather and seasons

`WorldClock` advances .8 game minutes per active real second (30 minutes per day).
Its six display phases use 06:00–20:00 for day/night preference matching.
N advances through phase boundaries; T retains the original day/night shortcut.
Skies interpolate existing night/morning/afternoon/sunset assets and lighting.
Each world caches one quantized blend at a time, retaining the original artwork.

Spring, Summer, Autumn/Fall and Winter rotate every five saved days, with a
20-day game year. Existing saved days map into this cycle without a migration.
Weather is derived from absolute six-hour slots, season, region and a saved
adventure seed with a local RNG. New adventures receive a random seed; old saves
without the optional field use legacy seed zero. Reload preserves conditions
and weather does not consume fish RNG. Spring favours rain, Summer clear
skies, Autumn clouds and Winter fog; Patag has extra fog. Every weather type
retains positive weight in every season. The first 30 game minutes of each slot
blend from the previous conditions. Shared metadata in `fih/weather.py` defines
six states: Clear, Cloudy, Raining, Storming, Thunder and Foggy. Internal drizzle
and fog IDs retain compatibility with authored fish preferences; discovered
index details and weather tooltips display the new readable names. Storm/thunder
remain eligible preference values, with no hard fishing availability restriction.
`WeatherRenderer` reuses surfaces for cloud cover, rain, storm wind, gradient fog
and occasional single soft lightning flashes, drawn before the HUD/minigame.
Rain density/angle, wind strength and clouds blend independently; fixed particle
motion avoids jumps when weather intensity changes. Thunder uses deterministic
irregular timing and a world-only flash capped at alpha 35. Winter Patag rain
mixes sleet; other regions keep their local material/vegetation treatment.
All rainy states wet materials; wind sways seasonal petals/leaves. Quiet audio
levels remain, with birds/crickets suppressed in rainy/stormy conditions.
Effects use saved
absolute time so reloads, pauses and midnight remain consistent. The fixed Abyss
scene omits terrestrial effects and keeps its night backdrop. Global season
bonuses still apply there, with fixed night/clear preference context. Weather,
season and time affect selection bonuses, never hard eligibility.

## Fishing and economy

`FishingSession` coordinates casting, shaking, bite, hook, reeling and a terminal
result. It reuses `fishing_rules` for eligibility, probabilities, lure scaling, capacity,
preferred bait and pity. `Reeling` uses substeps for control-bar physics and fish
movement; `VerticalPanel` renders the approved single-lane/single-meter V4 UI.
Bait is consumed once on bite, failures do not increase pity, and successful
captures update inventory plus permanent discovery counts exactly once.
The session snapshots the selected fish's actual bite probability before bait,
pity or discovery changes. Regular-fish probability includes the failed-boss-roll
branch when eligible; legendary probability uses the same gated roll as fishing.
This is encounter probability for that cast, not reeling success or a fixed rarity
percentage. A successful regular capture also snapshots whether it is new.
`HarborState` retains a transient seven-second, background-free single row under
Menu: name, an existing fish sprite fitted to 18x10, kg, rarity and the actual
cast bite percentage. All text uses
the 8-pixel prompt font on a shared baseline, with six-pixel gaps. Field labels
are omitted from the visible row. Repeat catches automatically resume shore
after the existing one-second pull animation. First discoveries retain a compact
200x96 V4 popup with the existing fish sprite/name, bestiary notice, bag usage and
Continue action; the summary sits above it. Starting a fresh cast clears the old
summary so it cannot overlap shake/reel prompts. Boss captures carry their original
bite probability into the existing progression/unlock/Victory flow.
An otherwise ready player at a regular fishing zone gets a direction toward the
region's legendary zone; regular zones still cannot roll the boss.

The integrated game replaces passive waiting with `ShakeSequence`: one visible
Q/W/E/R target in a circular keycap. Required work is
`max(2, round(18 * (1 - clamped_lure / 100) ** 2, 3))`, including owned/equipped
bait's lure bonus and clamping combined lure to 0–90. Each beat independently
samples a .42–.72 second target time, then lasts another .25 seconds for feedback.
A shrinking circle meets the target ring at that time. Perfect within .085
seconds earns 2 work, Good within .20 earns 1,
and Early/Late earns .5. One attempt is accepted per beat; wrong/missed beats earn
nothing and never remove progress. The letter changes on the next beat, without
repeating the previous target. Key-repeat/held-key guards prevent completion by
holding a key. Mouse clicks
inside the circular keycap are supported; square-corner clicks are ignored.
Shake uses a separate RNG, leaving
fish/weight rolls unaffected by its letter sequence. Only completing the inputs
allows the usual bite roll and single bait consumption. The legacy wait helper
remains for asset previews. Verification pilots supply actual inputs and are not
imported by the production game. Pause/F1 freeze the active beat and feedback.

F requests retrieval only during casting or shake, before a bite. The session
enters `retrieving`, then `cancelled` after .4 seconds. The existing catch-failed
rod pose and returning bobber animate the pull; no result/retry popup appears.
An empty cast has not rolled a fish or spent bait. Once a fish bites, F is inert
through hooking, Ready and reeling. Terminal cancelled sessions grant nothing.

Each `Reeling` starts with a one-second ready timer and both indicators at 62
on the 124-pixel logical track. Physics, progress and RNG stay frozen until the
timer expires; the renderer displays Ready in the existing V4 frame. The same
pause applies to every boss reel. Base gain still respects difficulty, multiplied
by `1 - progress_speed_penalty_pct / 100` from the individual fish profile. All 31
species author an integer 0–90 value; nine have zero, including an epic species.
Rarity does not supply a default penalty: omitted legacy/custom fields use zero.
Boss JSON mirrors each corresponding fish value and Encounter passes it into
every reel, including both Serpent phases. Runtime/data-audit checks reject invalid
values or mismatches. The renderer caches crisp rotated '-X% progress speed' text
only for positive penalties, reserving 14 extra pixels beside the original 40x108
frame on the side away from the player. Zero-penalty fish retain the plain 40x108
frame; combined bounds account for the visible label when clamping/avoiding prompts.
The original lane and single catch meter remain. Speed activity uses
1.15/1.3/1.45/1.6/1.75, while turn frequency uses 1.15/1.35/1.6/1.85/2.1.
Both multiply by `1 - .35 * resilience / 100` (resilience clamped to 0–90),
preserving each movement pattern. Existing resilience progress-loss protection
and control-bar sizing remain. Fish velocity eases toward the pattern's desired
motion with exponential response (faster for darts). Control acceleration also
eases toward the existing rise/fall forces. Substeps, control speed caps
and boundary clamps remain. Fonts load unmodified Spleen 2.2.0 BDF strikes directly
through SDL_ttf: 5x8 for world/inventory prompts, 6x12 for details/reel text,
8x16 for menus/names/shake keys,
and 12x24 for headings. Bitmap fonts render at native sizes without smoothing or
fractional scaling; the integer-scaled viewport enlarges them with the pixel art.
World captions use a complete dark outline, while panel text uses solid dark ink.
List names/status lines and hotbar numbers/icons have separate vertical space.
The bait and Inventory shortcut labels use the unmodified native 4x6 Misc Fixed strike from X.Org
font-misc-misc 1.1.3, with its public-domain notice and source/hash notes bundled.
Fonts are cached by strike and loaded locally; the Spleen BSD license is bundled.

All 31 species define preferred bait/season/time/weather and an authored
discovery clue in `data/fish.json`. Runtime loading and the audit validate these
fields. `preference_multiplier` gives matching bait its existing 3x multiplier,
season 2x, time 1.5x and weather 1.5x. Multipliers stack and never drop below 1;
base bite weights, luck and pity are preserved. Only region, spot and capacity
filter regular fish. A mismatch leaves the base weight intact; normalized
probabilities still depend on competing candidates. FishingSession reads live
season/weather at bite time and uses the same helpers as index/rule verification.

Legendary waters mix the region's capacity-eligible ordinary fish with a
separate legendary roll. `Progression.boss_ready` gates that roll by the existing
location, discoveries, rod and capacity requirements. Its base weight of 10
competes with 90 ordinary weight, modified by rod/bait luck and preferred bait's
threefold multiplier plus matching season/time/weather. Regular spot identities,
base weights and pity remain intact; the old time restriction is now a bonus.
`hook()` enters `boss_hooked` for a legendary species; `FishingState` replaces
itself with `BossState`, leaving the shore beneath it. This awards no fish until
the fight is won. Missed hooks consume the single bite's bait but award nothing.
An empty final-shore roll uses the no-bite result and consumes no bait.

`Economy` validates purchases/equipment/sales before changing data. It snapshots
progress, performs the mutation and saves; failure restores the snapshot. Each
catch stores species ID and its own weight. Sale values come from the fish JSON.

`Economy.rod_prerequisites` derives the lower-tier shop rods from the target's
island and sorts them by tier. `rod_purchase_issue` checks location, every missing
local prerequisite and gold before any mutation/save. Buying tier three therefore
requires tiers one and two, even if a legacy profile owns tier two without tier
one. Existing owned rods can still be equipped without paying again or enforcing
retroactive ownership requirements; save validation/schema remain unchanged.
The shop sorts by tier, marks prerequisite-locked rows, names missing rods in
details/footer and disables the buy button. Enter, mouse and direct service calls
all reach the same authoritative checks. A failed save rolls back both the
purchase and its implied next-tier unlock.

Shop rod prices are twice the previous amounts. Rod stats/capacity, fish payouts,
bait prices and boss rewards remain. `tools/measure_economy.py` samples real
selection/sale/purchase rules with successful-reel assumptions, while the separate
actual-input playthrough verifies earned progression and Victory. The balance
report distinguishes simulated catch counts from human difficulty or play time.
`Economy.bait_purchase_issue` shares exact shop-level/quantity/gold checks between
purchase validation and UI feedback. Bait shops filter by current-region shop
level before constructing rows, descriptions or loading item sprites. Later bait
is absent from navigation and item counts until visiting a shop that sells it.
Insufficient gold keeps regional stock visible with a precise cost message.
Owned bait in the Bag remains independent of shop stock. Mouse and keyboard
share transaction checks and cannot bypass the existing shop-level requirement.
`fih/inventory.py` defines a shared 30-fish storage capacity and usage/full-message
helpers. Both exploration input and direct `FishingSession` creation reject full
bags before cast state, RNG or bait changes. A session admitted at 29 can save its
thirtieth catch once; the next cast is blocked. Selling automatically frees space
through the existing transaction/save/rollback path and preserves discoveries.
Rods, bait and non-sellable boss trophies do not consume fish storage. Capacity is
not a new save field or a validation rejection: legacy oversized bags retain all
fish and can save/sell normally, with new casts blocked until below capacity.
The expanded fish inventory, merchant and discovery popup display stored count over 30.
`BagState` extends the shared economy layout with Rods/Bait tabs,
three visible rows and owned-only equipment actions. Rod actions are Equip and
Back; hold/stow uses slot 1 instead of a Put away action. Legacy nullable
`equipped_rod` is validated and saved, and both the exploration input
and fishing session reject casting without it. Bag purchases remain in shops.
Rod/bait changes use the same transactional save/rollback path and affect the
next cast's stats and rod sprite. HUD slot 1 shows only the equipped rod, or stays
empty without a rod; slots 2/3 open Equipment Bag/Index and recent catches occupy
4–7. The selected slot is transient, separate from saved equipped gear. Only
slot 1 plus an owned equipped rod permits casting; FishingState also checks it.
Player caches rod images/grips for both facings and draws the held rod in the
idle/walk poses in front of stall counters and before lighting. Fishing actions suppress that
held overlay and retain their original detached-rod animation. Changing saved
rod equipment makes slot 1 active on resume. Selecting slot 1 again toggles it
off; selecting a recent catch changes the held item. Bag/index/inventory are
utility shortcuts and preserve the active tool. Keyboard repeats cannot toggle
the rod or restart/cancel a cast automatically.
`FishingSession.retrieve` accepts only casting/shaking, before a fish bites.
F is inert during the bite prompt, Ready and active reeling; these encounters
finish through the existing hook/catch/escape rules. The bite prompt shows only
the hook control, while casting/shaking retain the pull-back hint.

`FishInventoryState` is a paused transparent overlay with a 6x5 grid connected to
the hotbar. Backtick toggles it, mouse/arrows select catches and a close button
or Esc returns to exploration. Old inventories above 30 use pages, with every
catch preserved. Gear never appears in this grid; inspecting changes no progress.

`MenuBackground` caches three water frames for each of four shared sky phases.
At draw time the computer's local `datetime.now().hour` selects morning (06-11),
afternoon (12-16), sunset (17-18) or night (19-05), without altering saved game
time or advancing the world. Main menu and
character selection draw this instead of a regional map. MainMenu's TitleMenu
retains shared keyboard/mouse hitboxes/navigation, but draws text-only actions
with cream lettering and a gold focus indicator. No decorative panels, icon
columns or button backgrounds are drawn on the main menu. Continue is added
only after a valid save loads; missing/corrupt saves start with New Adventure.
Entering/continuing still uses the same validated state/save transitions.

Main menu and exploration Pause both expose Islands through SeaChartState.
The main menu supplies a read-only saved-progress snapshot or an unsaved starter
preview; browsing/cancelling never creates or replaces a save. Choosing the first
island without a save enters character selection. With a save, the current island
resumes its stored position, while another unlocked island uses GameApp.travel's
existing equipment/lock/atomic-save gates. Failure restores the inactive menu
progress reference and leaves the snapshot/save intact. Success resets the state
stack to the destination. Pause selection of the current island closes both
selector and pause; other destinations travel normally. Active fishing/boss
Pause disables travel. M remains the exploration shortcut. Locked labels are ???.
The selector draws the existing level-select island sprites over cached ocean
tiles, connected by a dotted route. Locked nodes share a generic tinted silhouette
and question icon. The saved character's idle sprite marks current_region,
independently of destination selection; only its local blink timer advances.
Keyboard navigation and island hover/click use the same six destination hitboxes.

`FishIndexState` opens the current island's collection and offers Current island /
All islands tabs. Uncaught entries construct only a silhouette, Uncaught status
and their short authored clue; exact metadata is not put into the displayed row.
Captured entries reveal full preferences/weight/gear details from permanent
discoveries, independently of current inventory. Bait-shop attraction lists and
guide/shore prompts also avoid naming uncaught fish's preferred bait.
The island list reveals only saved `unlocked_regions`; other
entries use the existing question icon and generic ??? text. Locked entries never
construct fish rows, sprites, counts or hints and cannot open through keyboard or
mouse actions. Browsing an unlocked index does not travel or change progression.
Tabs, three visible rows, a scrolling detail panel and separate action/footer
areas preserve the shared V4 layout. Esc returns a browsed index to the island
list; B and Close dismiss the index.

## Progression and battles

`Progression` enforces exact local rod, capacity and spot gates. Regional bosses
can bite before regular fish have been discovered and after previous captures.
Their existing luck/preference probability applies to each eligible cast. Time is
a preference bonus, so a boss remains hookable outside its preferred time.
`Encounter` reuses pure attack geometry and alternates attacks with vertical reels.
Rod resilience reduces line damage and control sets reel bar height. Successful
reels reduce resistance; a broken line ends the encounter. `BossState` immediately
pops back to its shore, where the player must cast and hook a new legendary bite.
There is no attempt counter, Game Over state or encounter retry action.

Each `Encounter` owns a private random generator and an immutable `AttackPlan`
for the current round/phase. It samples droplet positions/timing, adjacent coral
routes, pulse centers, bounded runs of electric rules and non-repeating charge
lanes. The Serpent chooses rain/pulse in phase one (at most two consecutive copies)
and permutes electric/charge/grid in phase two without repeating the previous
order or its boundary attack. Regional bosses retain their unique mechanic.
Rendering and collision consume the same cached plan; drawing does not resample.
Coral starts in the hook's tile; a phase-two grid reanchors when its warning begins
after another attack. Warning durations and the vertical reeling rules remain.
Fresh encounters use independent random seeds; verification injects a seeded
generator at encounter construction without changing actual inputs or rewards.

Boss rewards are transactional and idempotent per encounter. The first capture
records a permanent trophy and awards the configured gold/equipment once.
Repeat encounters increment discoveries without duplicating those rewards.
Each win also updates a protected inventory stack for that boss. A stack uses
one slot, retains its favorite/held reference, and displays cumulative quantity.
The actual boss sprite is holdable through the existing inventory/hotbar flow.
Bosses remain non-sellable: quotes, Sell All and direct single-sale calls exclude
or reject them, and the UI labels them Trophy instead of calculating a price.
The optional `boss_inventory_version` field defaults to 1 for new progress.
Legacy documents without it validate first, recover existing trophies/counts in
memory, then mark version 1. Loading never rewrites the file; the next ordinary
save persists recovery. Existing full bags preserve their catches even when
recovery needs extra legacy slots. Repeat bosses share at most six stacks, so
non-sellable duplicates cannot permanently fill all thirty storage slots.
`complete_region` requires the full current required index and the boss trophy;
it can run after either a boss or regular catch. Early trophies may belong to an
unlocked, incomplete region, which save validation now permits. Completed/unlocked
region order and legacy completion compatibility remain validated.
After a saved island completion, `RegionUnlockedState` automatically congratulates
the player and offers Proceed or Stay here. Proceed uses validated/saved travel;
Stay here leaves the unlock available through the Sea Chart. A failed reward
save cannot show the popup, and failed travel retains the saved unlock and popup.
The final encounter requires five completed indices and Abyssal Rod. At 50%
resistance the Serpent changes art and combines previous attack mechanics. Victory
records the final discovery and grants exactly one Leviathan Rod.

The Abyss uses the shared casting/HUD flow at its fixed player position, retains
its night backdrop and final-boss music, and waits for a hooked Serpent bite.
The Sea Chart can revisit it after Victory for repeat fishing. Main-menu Continue
still resumes the earned Victory screen when saved there.

Optional secret/trash rolls retain fixed disjoint probability intervals and
ignore preference/luck/pity boosts. All rods can roll them. `optional_weight_bounds`
caps their centigram-grid weight to capacity; if the rod cannot support the
species' usual minimum, its size range scales down. Validation accepts these
small optional specimens, and sub-minimum sale values scale down proportionally.
Regular-fish and boss weight restrictions are unchanged.

The vertical panel uses anonymous dark, secret-lavender and boss-finned tracking
markers and three cached native skins. The actual fish sprite is never used in
the tracking UI. Ordinary escapes show a short recoiling line/snap and player
text, then pop back to the shore after 0.6 seconds with no confirmation menu.

## Persistence and testing

`fih/rarity.py` owns the shared seven-color presentation palette. Catch summaries,
discovery rows, stored-fish names and slot strips all use it; known Index and
merchant rows share those accents. Uncaught Index rows construct no rarity
metadata. Bright text uses a crisp dark outline (with bounded width where
needed) so white/gold remain readable on cream panels. Thin slot strips leave
the source artwork, slot numbers and favorite stars separate.
VerticalPanel caches recolored variants of existing alert PNGs once, retaining
their outline/glint and binary alpha, plus the unique secret alert frames.
AudioManager maps each rarity to dedicated hook/landing motifs with distinct
offline-synthesized voices. Bites use its reserved feedback channel as catches
do; runtime playback performs no synthesis or image/audio decoding.

`fih/motion.py` supplies deterministic cosmetic easing, line/flight geometry and
`RodVisual`. AssetManager shares its precomputed nearest-neighbor rod angles and
mirrors between characters; drawing does not rotate or load images. Player
attachment transforms follow the authored hand/foot anchors, and active rods
draw in the actor layer before foreground scenery. FishingState draws the line,
bobber and existing water effects from those attachment coordinates. Reel visual
feedback reads the active reel clock without modifying gameplay or RNG. Boss
visual clips have a resettable pose clock; scenery water/NPC loops use the
continuous world clock. See [animation verification](ANIMATION_POLISH_VALIDATION.md).

`Progress` is a versioned dataclass serialized to JSON. Validation checks IDs,
types, finite weights/time, ownership and ordered completion/unlock consistency.
`SaveManager` writes and flushes a temporary file in the same folder, then uses
atomic replacement. Invalid originals remain untouched on load and are backed up
before a new adventure replaces them. Pending boss awards are committed before
leaving; failed saving keeps the adventure open.
Unreadable adventures show a compact main-menu notice while keeping the original
file. Extreme numeric inputs and clocks without usable animation precision are
rejected before entering the world. Invalid audio settings, including overflowing
numbers or excessive JSON nesting, fall back to the existing quiet defaults.
One `SaveErrorState` is retained across repeated failed quit/save attempts, even
with help above it, so recovery does not require closing duplicate dialogs.

Pure rule tests use deterministic RNG and no game loop. Integration tests exercise
the actual states with temporary saves. Tools provide scripted input to the actual
Pygame app, capture images and complete new-save journeys without granted gold,
discoveries or victories. These tests establish functional behavior, not human
skill/difficulty balance or sound quality by listening.
