# Remaining phases: implementation and executed checks

This log records the sequential Phases 3–8. Final design, artwork and database
statistics remain authoritative. All scripted checks use isolated temporary saves.

## Phase 3 — Fishing

Implemented `fih/fishing.py`, `fih/time.py` and `fih/screens/fishing.py`; connected
the existing `fishing_rules`, `Reeling` and compact V4 `VerticalPanel`. Added
manifest-driven fishing poses and detached original rod artwork. Actual catches
record weights/discoveries/pity and save; bait is optional and consumed on bite.
Added continuous time and a free T day/night skip, regional sky changes and night
music. Walking, shops and travel cannot receive fishing input.

Executed: 33 unittest checks passed. `tools/verify_game.py --visible --output
artifacts/phase3` ran on the Windows SDL driver and completed an actual vertical
reel using feedback input, a missed-hook escape, save roundtrip and night skip.
Viewed all seven captured screens in the contact sheets. The single 40×108 reel
is beside the character and text remains inside its panels. This is scripted
input, not human playtesting. Original reeling physics and rod statistics remain
unchanged.

## Phase 4 — Economy

Added transactional `fih/economy.py`, scrollable inventory/rod/bait/merchant
interfaces and portrait-dialogue shop choices. The seven-slot hotbar contains
only owned rods/captured fish. Bait is purchased/equipped separately. Sale records
are removed while discoveries remain. Failed persistence rolls back transactions.

Executed: 35 unittest checks passed. Native `verify_game.py` completed four actual
reels, sold the catches for 264 G, purchased the 250 G Copper Rod, then purchased
and equipped Worm bait. Viewed the six economy/night captures; all text fit the
panels. Original prices and all five equipment stats were preserved.

## Phase 5 — Progression

Added fish index silhouettes/hints/counts, boss gates, transactional one-time
rewards, Region Complete, and Banago unlock. Integrated the original encounter
engine, attacks and vertical reels with real equipped stats and configured
resistance/line/attempt values. Three failed lines show Game Over; retry preserves
permanent progress.

Executed: 38 tests passed. `verify_progression.py --visible` completed the entire
new-save Balaring loop in 20 real catches, with real sales/upgrades and no granted
gold/discoveries. Passive missed reels exhausted all three attempts, retry reset
them, feedback-controlled reeling captured Ancient Catfish, and saved progress
showed six discoveries plus Banago unlocked. Viewed all nine captures. Input is
scripted; no human playtesting or balance claim is implied.

## Phase 6 — Remaining Regions

Generalized cached world loading and saved Sea Chart travel across all five
original maps. Added regional shops/music, spot/time-aware fishing and revisits.
Connected Coral Guardian, Moonlight Jellyfish, Thunder Eel and Phantom Shark.
Corrected two reference-rule issues: grid warnings now follow adjacent safe tiles
(the old stride could require impossible travel), and electric attacks judge
actual hook displacement rather than keys held against a boundary. No equipment
statistics or prices changed.

Executed: 40 tests passed. `tools/playthrough.py --visible` completed all five
regions from a new save with 113 catches (25/16/22/27/23), real economy, time/spot
gates and all five boss captures. The test pilot issued inputs only; no gold,
discoveries or victories were granted. Returning to Balaring preserved all data.
Viewed regional village/pier and boss captures in the contact sheets. The earned
save and machine-readable results are in `artifacts/phase6/`.

## Phase 7 — Final Boss

Added dedicated Abyss entry and Victory states, five-region/Abyssal Rod entry
gates, saved final completion and an idempotent Leviathan Rod reward. The second
phase begins at visible 50% resistance. Phase one uses droplets/rings; phase two
cycles full electric, charge and coral-grid warning/attack beats. Phase two lasts
4.8 seconds so all three 1.6-second beats can actually attack (a four-second round
would end during the last warning). Original equipment stats/prices remain intact.

Executed: 42 tests passed. The full native `playthrough.py --visible --final`
again completed all five regions, then actual passive input exhausted final-boss
attempts. Retry and feedback input captured the Serpent, displayed Victory and
saved all 31 species plus one Leviathan Rod. Viewed both phase/Game Over/Victory
captures. Continuing a completed final save does not duplicate the reward.

## Phase 8 — Polish and final verification

Completed the UI/audio/cache/save pass and updated the run/architecture guides.

- Cached canonical resource keys, assembled nine-slice surfaces, detached rod
  rotations/reflections, reel icons/control textures and percentage text.
- Corrected the rendered line tip, preserved fish-icon aspect ratios, added the
  missing splash presentation and made success/failure poses visible before
  result panels. The approved vertical physics/UI remain unchanged.
- Corrected night ambience overriding, added session volume/mute controls and
  three complete help pages, improved notices/large-gold alignment, moon icons,
  index capacity hints and final-entry hints.
- Tightened save consistency; pending boss awards are committed before exit and
  failed final rewards can be retried without duplication. Frame-limited checks
  report save failure instead of looping indefinitely.
- Added a double-click Windows launcher, `launch.cmd`; original asset/data files,
  prices/statistics, preview scripts and credit records are preserved.

Final executed checks:

```powershell
.\.runtime\python.exe -m unittest discover -v
.\.runtime\python.exe tools/audit_project.py --decode --output docs/audit_results.json
.\.runtime\python.exe tools/playthrough.py --visible --final --character girl --seed 733 --output artifacts/phase8-girl
.\.runtime\python.exe tools/verify_release.py --visible --output artifacts/release-final
.\.runtime\python.exe tools/verify_game.py --visible --output artifacts/polish-fishing
.\.runtime\python.exe -m compileall -q fih tools tests main.py audio_manager.py boss_rules.py vertical_ui.py ui_components.py
cmd /c launch.cmd -NoAudio -Frames 5
```

**46 tests passed.** All **762 images** and **38 audio files** decoded, with zero
missing references/dimension errors. The five documented stall-height notices
remain intentional map conventions.

Two complete native Windows journeys reached Victory and all 31 discoveries:
boy/seed 700 used 113 catches; girl/seed 733 used 110 (23/16/22/20/29 by region).
Both used actual RNG/reeling/economy/attacks and no granted progression. Final
Game Over/retry was exercised before Victory. The earned girl save resumed
correctly, equipped Leviathan Rod, revisited the final Victory without a duplicate
reward, retained all regions/indices, and continued regular fishing.

Viewed final menu, all help pages, sound, inventory, completed index, unlocked
chart, resumed Victory, native/letterboxed layouts, left-facing reel/pause/catch
and visible success/failure poses. No clipped/overlapping foreground-interface
text was observed in these captures. Actual Windows rendering used 1440×810 and
480×270 internal resolution; 1700×1000 and 480×270 windows were also checked.

### Native performance measurement

`artifacts/release-final/results.json` records 300 samples for each regional
walking scene and 300 regular-reeling samples. Measurement includes update and
render/present, excludes FPS sleeping, and uses the Windows driver at 1440×810.

| Scene | Mean ms | 95th percentile ms | Maximum ms |
| --- | ---: | ---: | ---: |
| Balaring | 3.221 | 3.997 | 4.450 |
| Banago | 3.213 | 3.908 | 5.635 |
| Sipalay | 3.212 | 3.937 | 4.535 |
| Patag | 3.199 | 3.791 | 4.176 |
| Mambulac | 3.211 | 3.935 | 4.428 |
| Vertical reeling | 3.313 | 4.063 | 4.656 |

All measured samples fit the 16.667 ms budget for 60 FPS on this machine. This is
not a performance guarantee on other hardware or every possible OS condition.

### Balance and remaining practical review

The two scripted journeys completed without progression deadlocks or unaffordable
capacity gates and stayed close to the original success-only catch-count target.
Those runs do not justify changing existing prices or rod/fish statistics, so
they remain untouched. The grid telegraph and final-phase scheduling fixes are
documented above. Human timing/difficulty, subjective audio quality and long-form
playtesting still require a person; audio decode/playback and scripted feedback
input do not establish those. The implementation of all eight phases is complete.

## Follow-up — rarity-specific catch feedback

The catch handler previously requested the same generic success sound for every
regular species. It now forwards the actual fish rarity to `AudioManager.catch`;
boss trophies use Legendary. Existing assets are reused without regeneration:

| Catch rarity | Existing cue |
| --- | --- |
| Common | `catch_success` |
| Uncommon | `bite_uncommon` |
| Rare | `bite_rare` |
| Epic | `bite_epic` |
| Legendary | `captured` |

The source catch WAV was verified non-silent. Its previous inaudibility on the
user's session was not independently established. Catch playback now has a
reserved channel so ordinary effects cannot drop/interrupt it, briefly ducks
music, then restores the current master volume without restarting the track.
T in the Sound menu cycles through the five catch previews.

Executed: **49 tests passed**, including five distinct non-silent cue assets,
channel saturation, music restoration/mute, and exactly-once rarity forwarding
from a real fishing capture. A native Windows mixer run at 44100 Hz/stereo played
all five previews to completion and restored music after each. Results and the
visually inspected Sound panel are under `artifacts/catch-audio/`. Playback state
was verified; subjective listening is not claimed.

## Follow-up — text readability and user-friendly controls

The previous `Font(None, 13)` produced only eight-pixel-high text. Fonts now use
Pygame's explicit bundled font at predictable sizes: 11-pixel secondary text,
13-pixel main text, 18-pixel headings and a 28-pixel title. Added
darker cinnamon ink and two pixels of paragraph leading. Nearest-neighbor game
scaling, the 480×270 canvas, environments and V4 component artwork are unchanged.

Reflowed inventory/shop/index panels into separate header, list/detail, action
and feedback areas. Actual Buy/Equip/Sell/No-bait/Back buttons support mouse input;
details scroll under the pointer and the scrollbar can be clicked. The index has
a Next Region button. Added help-page buttons, sound/volume/mute/preview buttons,
a chart Back button, clickable hotbar/inventory, and F1 contextual quick help.
Disabled actions remain visibly distinct and cannot charge the player.

Dialogue, information panels and credits scroll without losing content. The
introductory guide now fits in one readable view. Hotbar numbers no longer share
space with item images; the inventory button dims during an active minigame.
Boss result buttons say Continue or Retry as appropriate. Electric instructions
sit outside the moving-hook arena with a solid high-contrast background.

Modified: shared asset/font/UI helpers; economy/index/dialogue/overlays/HUD/chart/
boss screens; global help input and the tiny reel percentage font. Added
`tests/test_readability.py` and updated the old dialogue-clipping test to use the
actual scrollbar bounds. No fish/rod/bait statistics, RNG rules or reel physics
changed.

Executed: **58 tests passed**, including readable font metrics, every fish/rod
name fitting its row, non-overlapping action bounds, real mouse purchases/sales/
equipment/navigation, pointer-specific scrolling, complete long text, and help
freezing/resuming fishing. Native Windows checks ran the main menus, shops,
inventory, collection, all help pages, dialogue/credits (including the end),
letterboxing, native size, catch/escape and boss interfaces. Captured screens in
`artifacts/readability/` were viewed for layout and legibility.

The full girl/seed-733 native playthrough again reached Victory, all 31 species,
all six bosses and a successful revisit in 110 catches. A separate Balaring run
again verified Game Over/retry and completion in 20 catches. The updated UI also
remained inside the 60 FPS frame budget in the sampled native release check.
All of these inputs were scripted; player saves remained isolated.

## Follow-up — crisp text edges

The readability change initially enabled font antialiasing. Its blended edge
pixels looked blurry when enlarged with the game's pixel-art canvas. Disabled
antialiasing for shared labels/buttons, cached scrolling text and the reel's
percentage. Larger font sizes, spacing and V4 layouts are retained.

Executed: **59 tests passed**. The new regression checks fully opaque or fully
transparent glyph pixels across all four UI font sizes, scrolling paragraphs
and the reel percentage. A native Windows run rendered 13 menu/dialogue/help
screens and completed 60 clock-driven frames with an isolated save. Visually
checked the captured 1440×810 window and the UI contact sheet. Captures and the
run report are under `artifacts/crisp-text/`.

## Follow-up — show the fish while landing it

Successful regular catches now lift the existing species sprite from the bobber
toward the rod for one second. A two-line V4 banner immediately identifies the
fish, rarity and weight. The sprite stays inside the visible world area, clear
of the banner and hotbar, including when facing either screen edge. The result
card follows with the same identity, rarity, weight, value and inventory notice.
Space repeats during the reveal cannot dismiss it; Enter, Escape and the result
card's Continue button retain their existing controls. F1 freezes the reveal.
No new artwork, awards, fishing states or reeling physics were introduced.

Executed: **60 tests passed**, including actual capture, immediate identification,
Space/F1 input, the reveal-to-card transition, exactly-once rarity audio and saved
inventory. Every regular species' original opaque sprite pixels were checked
at both screen edges over three reveal positions. Native Windows fishing and
economy checks completed captures, escapes, sales and purchases. The release
check also rendered a left-facing catch, resumed a completed isolated save,
verified the one-time reward, and sampled all five regions and vertical reeling.
Viewed the reveal and result screenshots under `artifacts/catch-reveal/`.
All verification was scripted and used isolated saves.

## Follow-up — compact hotbar and text above the character

Removed the full-width exploration/fishing hint panels. Casting, waiting, bite,
reeling, catch and escape messages now use small, crisp text above the actual
character silhouette. A one-pixel ink outline keeps letters readable over the
regional scenery without a filled background. Bite text clears the rarity
alert; reeling text avoids the unchanged vertical meter, including screen-edge
fallbacks. Catch text stays above the lifted fish. Underlying exploration hints
are hidden while another state controls gameplay.

The hotbar is now 160×32 instead of 210×44, about 45% less area. All seven slots
retain number keys, mouse input, equipped-rod highlighting and separate space
for numbers and the existing item art. The inventory button was replaced with
plain `I: Open Inventory` text above the hotbar; its text remains clickable.

Executed: **63 tests passed**. Added bounds/transparency checks for the compact
bar, inventory text and above-character messages, plus actual casting/bite/reel
render checks for absent hint panels and non-overlapping alerts/meters at both
screen edges. Native Windows fishing/economy and release checks passed with
isolated saves. Viewed captures for casting, waiting, caught fish, both reel
orientations and the populated hotbar under `artifacts/compact-hud/`. No
artwork, fishing rules, rarity sounds or save format changed.

## Follow-up — bosses are hooked through fishing

Removed direct boss challenges from exploration and the Abyss. F now casts in
all fishing zones. In legendary waters, eligible bosses can bite after the
normal casting/waiting sequence; their gold alert and legendary bite cue use
the existing assets. Space hooks the bite and replaces the fishing state with
the existing fight. No trophy or inventory fish is awarded on hooking. Existing
index, exact rod, capacity, location, time and uncaptured-boss gates still apply.

Assigned preferred baits in `data/fish.json`: Ancient Catfish/Worm, Coral
Guardian/Shrimp, Moonlight Jellyfish/Glow Worm, Thunder Eel/Minnow, Phantom
Shark/Squid and Abyssal Serpent/Mystic Bait. Each legendary base bite weight is
10 against 90 ordinary weight, modified by rod and universal bait luck. Matching
bait triples legendary selection weight. For example, Ancient Catfish changes
from about 12% to 29% with its required rod and Worm; the Serpent changes from
about 16% to 41% with Mystic Bait. Bait is optional and consumed once on a bite.

Regular spots retain their original distributions and vertical reeling.
Legendary waters can also yield time/capacity-eligible ordinary regional fish.
The Abyss has no ordinary species, so a failed legendary roll shows No bite and
keeps the equipped bait. Its fixed angler position, night scenery and final music
remain. Missing a legendary hook awards nothing; captured bosses cannot bite
again. Boss attacks, reels, retries, rewards and the two Serpent phases remain.

The fish index lists preferred bait and actual odds with the required rod; bait
shop details name attracted bosses. Guides explain casting/hooking instead of
challenging. Above-character hints identify missing requirements with B. Fixed
the new Abyss shore HUD to show its one-species index rather than six entries.
The save schema is unchanged.

Executed: **70 tests passed**, including 4,000 real session bite rolls matching
expected probabilities, all six cast/bite/hook input routes, gate enforcement,
missed hooks, bait depletion/saving, no premature awards, no duplicate trophy
bites and empty-cast bait retention. The native girl/seed-733 new-save playthrough
earned all 31 species and six bosses, reached Victory, exhausted/retried final
attempts and revisited Balaring with permanent progress intact. It made 147
casts: 136 ordinary catches, six legendary hooks and five empty Abyss casts.
A separate native Balaring run verified Game Over/retry and Banago unlocking.

Native menu checks and prepared-progress UI checks rendered the six preferred
baits, index hints/odds, legendary alerts, fights, fixed Abyss shore and empty
result. Viewed the guide, index, bait-shop, casting and final-shore captures.
The prepared UI fixtures are separate from the earned playthrough. Asset audit
decoded 762 images and 38 audio files with zero errors across 811 references.
Artifacts are under `artifacts/legendary-bites/`; all saves were isolated and all
input was scripted.

## Follow-up — reel readiness, rarity, resilience and island choices

Every regular and boss reel now starts with one second of Ready time. The fish
and green bar remain at logical midpoint 62/124; capture progress, velocity,
movement elapsed time and RNG stay frozen until the timer ends. The existing V4
panel shows a cached, crisp Ready label and resumes its percentage afterward.
Focus/pause/F1 continue to freeze the activity. Controls, gravity, one-lane/one-
meter layout and regional movement patterns are retained.

The user confirmed that rarer fish should gain capture progress more slowly.
Common through Legendary use gain multipliers 1/.9/.8/.7/.6, still scaled by
difficulty. Activity uses 1/1.1/1.2/1.3/1.4, affecting swim speed and target-change
frequency. Resilience reduces that activity by up to 31.5% at 90 resilience,
alongside its existing progress-loss and line-damage reduction. Rod control
still enlarges the green bar. Shops, fish hints and the guide explain resilience.

Removed the attempt counter, Game Over state and encounter retry action. When
the line breaks, the existing battle exits to the same shore with a short escape
notice. The next encounter requires another cast, eligible legendary bite and
hook. No reward or discovery is granted by a failed encounter, and bait already
spent on its bite remains spent. The same flow applies to the Serpent.

After a successfully saved regional capture, Congratulations automatically shows
the captured trophy, completed index and newly unlocked island, with Proceed and
Stay here buttons. Proceed uses saved travel; Stay here (or Esc) keeps the
destination available through M. Save failures cannot falsely announce an
unlock; travel-save failure keeps the popup, existing reward and unlocked island.
Final capture still enters Victory and grants the one-time Leviathan Rod.

Executed: **80 tests passed**. New checks cover both held/released input during
Ready, frozen RNG/indicators/progress, boss readiness, long-frame safety, actual
rarity gain, resilience's speed/target-frequency effects, F1 freeze, repeated
losses requiring fresh hooks, saved unlock choices, later Sea Chart travel and
award/travel rollback without duplicate trophies. Updated legacy pure-logic
tests and the standalone boss preview for the revised loss policy.

The native Windows girl/seed-733 new-save playthrough again completed all five
regional indices, both Serpent phases, all 31 discoveries and Victory, preserving
progress on revisit. It deliberately lost the Serpent, returned to fishing and
hooked a fresh encounter before winning. A separate native Balaring run verified
the same loss/re-fishing path and automatic island popup. Native regular-fishing
checks verified the centered pause, capture/escape, selling and equipment.

Prepared UI fixtures separately clicked both Stay here and Proceed for all five
unlocks, including entry into the Abyss, and verified saved destinations and no
duplicate trophies. The release check resumed a completed save, verified the
one-time reward, rendered both orientations/help/pause interfaces and sampled
all regions plus 300 reel frames below the 16.7 ms frame budget. Viewed readiness,
loss and island-popup captures under `artifacts/pacing/`. All inputs were scripted
and all saves isolated. Asset files and the save schema are unchanged.

## Follow-up — square hotbar slots

Changed the seven 20×26 hotbar slots to 24×24 squares, centered in a compact
188×30 frame. Existing rod/fish art and number labels occupy separate vertical
space; mouse hitboxes use the same square geometry. The inventory text remains
above the row. No asset files were replaced.

Executed: **80 tests passed**, including square bounds, number/icon separation,
icon containment, non-overlapping hitboxes and mouse equipment/inventory input.
Native Windows fishing/economy verification passed and the populated night HUD
was visually checked. Captures use isolated saves under `artifacts/square-hotbar/`.

## Follow-up — relaxing audio, slower time, weather and seasons

Reduced default category levels to Music 45%, Ambience 30% and Effects 80%,
with additional wave/waterfall trims. The wave loop now has a linear gain of
.04725, and regional music .2475 at full Master. Native Windows reproduction
found that the old ambience fade restored its channel to 1.0 after 1.2 seconds,
overriding the intended quiet level. Ambience gain now lives only on the cached
sound while the channel fades to unity, so fade completion and volume changes
cannot make the waves loud or attenuate them twice. Protected rarity catches,
music ducking, mute and track continuity remain.

The Sound panel has four keyboard/mouse rows and retains catch previews. Atomic
sound preferences are stored separately in `sound-settings.json` beside the save.
Loading an old adventure needs no migration; missing/bad preferences use soft
defaults. Failed preference writes preserve the previous file and report in the
Sound panel.

Changed the old six-minute full day to 30 active real minutes. Added Predawn,
Morning, Day, Afternoon, Sunset and Night, using cached blends of the existing
four regional sky assets and lighting. T still switches day/night; N advances
one phase. Existing fish/boss day/night gates remain 06:00–20:00.

Added deterministic Clear/Cloudy/Drizzle/Fog weather, gently blended across
six-hour slots, plus 28-day Dry/Wet seasons. Wet weather favors drizzle and
Patag favors fog. Rain/fog use lightweight cached procedural surfaces, not
replacement art. The HUD identifies phase, season/day and weather. Conditions
survive reload through saved day/time and never consume fishing RNG, modify
selection odds or obscure the HUD/reel. The Abyss keeps its fixed night scene.

Executed: **93 tests passed**, including the full day duration, phase boundaries,
season/year rollover, skip/save/pause behavior, deterministic seasonal weather,
midnight continuity, sky-cache reuse/HUD bounds, soft mix, fade completion,
protected catch audio, mouse/keyboard category controls, settings reload and
atomic-write failure. Native Windows mixer verification played all five catch
cues to completion, restored music, and measured waves at .046875 sound gain
with channel gain 1.0 after the fade. Subjective listening was not claimed.

The native girl/seed-733 new-save playthrough reached Victory, all 31 discoveries,
both Serpent phases, loss/re-fishing and a successful revisit. Native UI captures
cover all six phases, all four weather conditions, Wet season in all five shores,
the fixed Abyss and saved Sound controls; the captures were visually checked.
The native release sample remained below 16.7 ms for all five regions and 300
reel frames. Artifacts are under `artifacts/atmosphere/`; fixture captures are
separate from the earned playthrough, and all saves were isolated. Existing
asset files and the adventure schema are unchanged.

## Follow-up — interactive shake before a bite

Replaced the integrated game's passive wait with one Q/W/E/R prompt at a time.
The prompt is a small existing V4 keycap above the angler, with a readable hit
count and feedback. Keyboard or mouse can answer it. Correct presses select a
different next letter; wrong answers keep progress. A .35-second input cooldown,
key-repeat filtering and release tracking prevent holding/spamming keys from
instantly completing the stage. Pause/F1 preserve the prompt, cooldown and time.

Required hits are `max(4, 18 - ceil(min(80, combined_lure_speed) / 5))`, with lure
clamped at zero on the lower end. Wooden Rod needs 16, Copper 14, Abyssal 5 and
Leviathan 4 without bait; Worm shortens Wooden to 15. Letters have their own RNG,
so answers do not change fish selection/weights. Idle time cannot produce a bite.
The last correct prompt permits the normal weighted bite roll; bait consumption,
rarity alerts/audio, Space hooking, centered Ready pause and vertical reeling
remain. The same sequence precedes legendary and final-boss bites.

Executed: **102 tests passed**, including idle-no-bite/no-bait-consumption,
all-rod/bait lure scaling, random single-letter changes, wrong/rapid/repeated
input, one bait per bite, independent fish RNG, real mouse/keyboard input,
pause/resume and prompt/font bounds for both characters at both screen edges.
Updated existing rule/input checks and verification pilots to answer prompts
explicitly; no auto-solver is part of the runtime.

Native Windows rod-comparison fixtures verified 16/15/14/5 prompts, wrong-key
feedback, actual clicks, paused prompts, saved bait consumption and the transition
to a bite and Ready reel. Native capture/escape/economy checks passed. The new-save
girl/seed-733 playthrough again earned all 31 species, completed all six bosses,
lost and re-fished the Serpent, reached Victory and revisited Balaring. Captures
under `artifacts/shake/` were visually checked for readability and overlap.
All verification inputs were scripted and saves isolated; existing artwork,
weather, sound settings, boss gates and adventure save schema remain unchanged.

## Follow-up — smoother input/movement and smaller captions

Shake now buffers one early correct tap during its .35-second interval. The tap
is acknowledged immediately and applies when the interval ends, preserving lure
pacing. A Queued caption distinguishes that accepted tap; further presses cannot
queue extra progress. Held/repeated key protection, wrong-key behavior, separate
letter RNG and paused prompts remain intact.

Reel fish velocity eases toward its target instead of instantly reversing.
Pattern-specific response preserves faster darts and gentler hovering. Control
acceleration eases into the existing rise/fall forces. Original speed caps,
substeps, track bounds, rarity gain, resilience effects and one-second Ready
time are retained. There is still one vertical lane and one capture meter.

Above-player and Open Inventory captions now use a crisp 10-pixel font instead
of 11; the shake letter uses 16 instead of 18. Menu/body fonts are unchanged.
The inventory text's clickable bounds follow its new size. No antialiasing or
filtered scaling was introduced.

Executed: **106 tests passed**, including early-input buffering without automatic
completion, queued pause/resume, eased direction/control changes, comparable
motion at 30/60/120/240 updates per second, smaller-font routing and binary-alpha
text edges. Native Windows shake checks passed for keyboard/mouse input, wrong
keys, pause, bait and transition into Ready/reeling. The full girl/seed-733
new-save playthrough reached Victory, all 31 discoveries, loss/re-fishing and
a successful revisit. Smaller captions were visually checked in the rendered
shake and village scenes under `artifacts/smoothness/`. All verification was
scripted with isolated saves; artwork and the save schema remain unchanged.

## Follow-up — status HUD polish in the existing art style

Reworked the exploration header into three aligned, equally tall V4 plates:
location/index, phase/weather, and day/clock/gold. Reused existing panel, chart,
book, sun/moon and coin assets. Shared baselines, inset padding and subtle rules
separate primary/secondary rows. The phase/weather group now has a dark cinnamon
plate with cream type; its season line is shorter. Collection pips correspond
to the region's actual species count, including the Abyss's single entry. The
clock aligns right, and large balances use compact M/B/T formatting. Fonts remain
crisp, with no replacement artwork or changes to world captions/hotbar.

Executed: **106 existing tests passed** after updating the expected split
level/index labels. Native Windows prepared scenes checked all six region names,
predawn/sunset/night, wet/dry metadata, the user's Day 2 / 03:59 / 248 G case and
large balances. Measured every rendered label inside its plate's content inset
and checked plate separation; viewed the actual 1440-wide HUD and Mambulac scene.
Captures/results are under `artifacts/hud-enhancement/`, using isolated saves.

## Follow-up — cleaner status HUD

Simplified the header after user feedback: consistent cream plates, no extra
divider rules, no map/book/phase icons or redundant collection pips. The coin
remains as a money cue. Level/index align at opposite ends of their row; phase
and weather center naturally. Muted secondary text and a whitespace separator
replace the heavier center styling. All status information remains visible.

Executed: **106 tests passed**. Native Windows scenes for all six regions
confirmed that label bounds stay inside the existing padded cards. Viewed the
1440-wide Night / Day 2 / 03:59 / 248 G header; captures and results are under
`artifacts/hud-clean/`. No artwork, gameplay, hotbar or save-format changes.

## Follow-up — owned-item Bag, equipment gates and compact icon HUD

I or the backpack shortcut now opens a Bag with Rods, Bait and Catches tabs.
Only owned rods and positive-quantity bait are shown. Equipping/switching either
item saves transactionally and changes the next cast's rod sprite, stats, lure
requirements and bait modifiers. Put away allows a genuinely unequipped rod;
the nullable equipment state saves/reloads, removes its hotbar highlight and
blocks F plus direct fishing-session creation. Rod core stats fit the first
detail view; longer explanations scroll. Purchases/selling stay with merchants.

Moved time/weather into two bottom-right pixel icons with hover/click details.
H cycles time, weather and hidden details; tooltips display actual clock/phase,
season name and next phase/weather-roll countdowns. The 2/28 seasonal fraction
is no longer displayed. Day/gold are background-free at top right and Menu is a
top-center pause button. The location/index plate and square hotbar remain.
Weather/clock glyphs are cached pixel UI drawings alongside existing sun/moon
and backpack art. No existing artwork was replaced.

New adventures receive a saved random weather seed. Conditions continue to roll
with season/region probabilities and survive reload without re-rolling. Save
version 1 reads old files with legacy seed zero; invalid seeds are rejected.
The optional new field and nullable equipped rod extend the previous data model
without discarding existing progression. The shake stage shows only its letter,
Shake title and feedback, with no visible hit fraction. Reel motion brakes gently
near track ends, retaining rise/fall controls, rarity/resilience and Ready time.

Executed: **116 tests passed**. New checks cover owned equipment and actual cast
data/sprites, put-away/save/re-equip casting gates, failed-save rollback, tab/
action bounds, hover/H/menu controls, hidden counters/backgrounds, tooltip/reel
separation, legacy/new weather seeds, invalid data and edge braking. Native
Windows mouse/keyboard verification equipped Copper and Shrimp, saved/reloaded
them, blocked an unequipped cast and used both in the next cast with one bait
consumed at the bite. Viewed all Bag tabs, HUD, pause menu, hover details and
counter-free shake captures under `artifacts/bag-hud/verification/`.

The full new-save girl/seed-733 native playthrough again completed every region,
all 31 species, both Serpent phases, loss/re-fishing, Victory and a successful
revisit. The release check resumed an old completed save, verified one-time
rewards and stayed below 16.7 ms across all five regions and 300 reel frames.
Prepared UI items were separate from earned playthrough progress; all testing
used scripted input and isolated saves.

## Follow-up — index island discovery and view selection

The fish index now opens with Current island selected and provides an All islands
tab. All islands shows unlocked island names and discovery totals, while every
locked island is a generic ??? entry using the existing question icon. Its fish,
artwork and hints are not constructed or exposed. Enter/Open index rejects locked
entries; newly unlocked islands become available from saved progression. Browsing
an unlocked index never travels or mutates progress. Tabs support mouse and Tab;
Esc returns a browsed index to its list and B/Close dismiss the screen.

Executed: **121 tests passed**, including five new tests for disclosure gates,
current/all navigation, preserved discovery/hint behavior, unlock visibility,
unchanged progress and layout across all island indices. Windows UI verification
used isolated prepared progression and checked mouse/keyboard switching, rejected
locked entries including the final island, revealed a new unlock, opened its
index and returned to the current island. Captures and machine-readable results
are in `artifacts/index-islands/`; viewed the locked list and unlocked fish screen
to confirm readable text, aligned controls and separated detail/action areas.
No asset, save schema or fishing-rule changes were needed.

## Follow-up — equipped rod only in hotbar slot 1

Slot 1 now displays only the equipped rod. Other owned rods stay in the Bag;
recent catches occupy slots 2–7. Putting away the rod leaves slot 1 empty rather
than shifting catches or another rod into it. Hotbar selection never changes
equipment, so an empty slot cannot bypass the Bag/casting equipment requirement.

Executed: **121 tests passed**. Updated existing equipment and mouse-navigation
checks cover a single displayed rod, replacing it through the Bag, reserving an
empty slot 1 and blocking re-equipment through an empty hotbar slot. Native
Windows Bag/HUD verification passed again; inspected equipped and unequipped HUD
captures in `artifacts/hotbar-equipped-only/`. Fishing, artwork and saves retain
their existing behavior.

## Follow-up — readable native pixel typography

Replaced the generic TrueType text rasterized at 10–13 pixels with the unmodified
Spleen 2.2.0 bitmap strikes: 6x12 for captions/details/reel labels, 8x16 for menu
buttons and item names, and 12x24 for screen headings. The asset manager loads BDF
fonts directly, caches each native strike and reports missing font resources.
No font interpolation, extra dependencies or runtime downloads are needed. Font
sources, upstream release links, BSD license and game/pack credits are included.

World and Bag captions now use the larger 12-pixel strike with complete dark
outlines. Location secondary text uses the same high-contrast ink as its heading.
Separated list name/status baselines and hotbar number/icon placement; shortened
the five-button shop Back label so it remains fully visible. Index silhouettes
are labelled Undiscovered fish to fit the larger name font. Kept the compact boss
header at 16 pixels to leave its resistance/durability rows clear. Corrected the
controls page to describe hotbar selection; equipment stays in the Bag.

Executed: **121 tests passed**, including native font/capital metrics, complete
equipment/species names, solid pixel edges, separate hotbar glyph/icon bounds,
shop actions, index tabs, caption/meter/alert separation and cached frame assets.
Native Windows Bag/HUD, island-index and all six legendary cast/hook checks passed.
The release check resumed 31-species progress, verified one-time rewards, exercised
all menu/help pages, caught a fish with the approved vertical reel and checked
integer-scaled/letterboxed rendering. All sampled region and 300 reel frame costs
stayed within 16.7 ms (maximum 9.481 ms for this run).

Viewed captures under `artifacts/readable-pixel-text/` for HUD, rods/bait/index,
shake/reel/catch prompts, boss headers, controls, Sound, pause, main menu and
Victory. Text remains sharp and bounded; original UI/environment/fish artwork,
save format, single-lane reel and fishing balance are preserved.

## Follow-up — 30-fish Bag capacity

Added a shared 30-fish storage limit, one space per stored regular catch. The Bag
header shows actual usage on every tab, with rod/bait labels in separate rows;
catch cards and the fish merchant also show usage. Full bags replace the idle
cast hint with a two-line instruction to sell fish. Both the exploration F input
and direct FishingSession creation reject a full bag before spending bait or
changing cast/RNG state. Selling one or all fish frees space through the existing
atomic transaction; discoveries remain permanent. Equipment and non-sellable
index trophies do not use fish slots.

No save-format change or catch deletion was introduced. Existing saves above
30 retain every stored fish, can save/sell normally and stay blocked from new
casts until below 30. A failed sale rolls back storage, gold and discoveries.

Executed: **127 tests passed**. Six new regressions cover usage on every tab,
the actual saved thirtieth catch and blocked next cast, all six legendary/full
bag gates with unchanged bait/RNG, selling one to resume, failed-sale rollback
and a 35-fish legacy-save round trip followed by selling. Native Windows input
verification caught fish 30, opened the full Bag, blocked F without mutation,
walked to the merchant, sold one with the mouse and cast again. Viewed the Bag,
full-bag hint and catch card for readable text with no overlapping controls.
Captures/results are under `artifacts/fish-bag-capacity/`.

The full Windows girl/seed-733 playthrough completed all five regional indices,
all 31 discoveries, both Serpent phases, a line-break/re-hook, Victory and a
successful revisit with this limit enabled. Prepared storage UI checks and the
earned-progression playthrough used separate temporary saves.

## Follow-up — season icon in the bottom HUD

Added a third square status icon to the left of weather/clock at bottom right.
The cached season calendar reuses the original sun for Dry and water-drop sprite
for Wet. Hover/click opens the existing readable tooltip with the current season,
next season and remaining game days/hours/minutes. H now cycles clock, weather,
season and hidden details; live fishing uses the same controls. The Abyss shows
a moon calendar and explains that it is outside seasonal weather. The seasonal
day fraction remains hidden and existing 28-day season behavior is unchanged.

Executed: **127 tests passed**. Extended existing checks cover season icon bounds,
hover/click/H navigation, Wet/Dry and Abyss details, plus the final minute of Dry
rolling into Wet with a full new season remaining. Windows Bag/HUD verification
passed and captured Dry, one minute before rollover, Wet after rollover and
season details during shake. Viewed `artifacts/season-icon/` captures to confirm
the calendar and tooltip are readable and separated from hotbar/fishing prompts.
No new artwork files, save fields or fishing rules were introduced.

## Follow-up — equipment Bag, expanded fish inventory and visible held rods

Separated the two interfaces. Slot 1 holds the equipped rod, slot 2 opens the
Equipment Bag and slot 3 opens the Fish Index. Recent-catch previews occupy
slots 4–7. Bag now has only owned Rods/Bait tabs; Tab wraps correctly between
the two. Backtick or the plain Inventory shortcut expands a 6x5 fish grid upward
from the hotbar. Mouse/arrows inspect catch name, rarity, weight and sale value;
backtick/Esc/X closes it. Extra pages preserve every catch in old oversized saves.
Storage remains 30 fish, independent of equipment, with full-inventory messages,
merchant selling and permanent discoveries preserved. The grid pauses the world.

Casting requires an owned equipped rod and active slot 1. Selecting Bag, Index
or a recent catch puts the rod down; F explains how to hold it again without
spending bait or changing progress. A new equipped rod becomes active on resume.
Player draws the original rod sprite at its grip for idle and walking, mirrors
it for both facings and suppresses this overlay during the original fishing
actions so no second rod appears. Cached variants avoid frame-time asset loads.

World/F-cast prompts, shake captions, hotbar numbers and Inventory text now use
the original 5x8 strike of the existing Spleen font; larger menu/item/detail
fonts remain. Font provenance/license documentation was updated. Main menu and
character selection use a dedicated cached V4 panel layout with existing rod,
fish, book and backpack art, without drawing the Balaring map behind them.

Executed: **133 tests passed**. Six new tests cover slots/open/close/switching,
unequipped and unheld casting gates, saved gear and actual cast agreement,
visible mirrored idle/walking rods for both characters without reloads, paused
expanded-grid inspection and legacy paging, dedicated start screens and compact
prompt metrics. Existing tests were updated for separate equipment/fish storage,
hotbar geometry, smaller solid pixel text and repeated Bag Tab wrapping.

Windows UI verification captured the new start/character screens, equipment
tabs, rod holding/walking in both directions, slot-3 index, blocked unheld cast,
expanded fish grid and the unchanged vertical reel. Capacity verification saved
fish 30, rejected another cast, sold one and resumed. Full girl/seed-733 playthrough
again reached all 31 discoveries and Victory through both Serpent phases and a
real loss/re-hook, then revisited Balaring. Release verification resumed an old
completed save, checked rewards and all help/menu screens, caught a fish, and
stayed within 16.7 ms across sampled shores and 300 reel frames (max 8.627 ms).
All test saves were isolated. Viewed captures/results in
`artifacts/equipment-inventory/` for readable text and separated controls.
No save schema, regional environment or vertical fishing balance changes.

## Follow-up — clean text-only main menu

Removed the title-card frame, decorative side panels/icons, button backgrounds,
subtitle and instruction footer from the main menu. A flat dark backdrop carries
the centered FIH title, full name and cream text actions. Gold text and a small
arrow identify keyboard/mouse focus; existing hitboxes and activation behavior
remain. Continue is absent on first play and for invalid saves, and appears first
only after a valid save loads. The remaining actions reflow without an empty row.
Character selection retains its existing card interface on the quieter backdrop.

Executed: **133 tests passed**. Updated existing save-flow checks assert Continue
is absent for missing/corrupt saves and first after creating a valid save; new
adventure confirmation, resume, scaled mouse selection and save preservation pass.
Native Windows UI verification captured fresh and saved main menus and exercised
character selection, equipment, expanded inventory and fishing before returning
through Save & Main Menu. Viewed `artifacts/clean-main-menu/` captures to confirm
the five/six-item layouts remain centered, readable and free from panel/button
backgrounds. No gameplay, save data, artwork or other screen button styles changed.

## Follow-up — compact location card, timed shake and voluntary retrieval

Reduced the location card from 156x40 to 132x32 native pixels, using a 12-pixel
region title and 8-pixel level/index summary. The main menu now uses a calm
night-water scene assembled from existing shared sky/water artwork, cached in
three slow animation frames with a muted moon reflection. Text-only actions,
gold focus and conditional Continue remain; no region map or button panels.

Slot 1 now toggles hold/stow, including mouse selection. Bag, Index and fish
inventory are utility shortcuts that preserve the held item, so closing them
requires no reselect. Keyboard-repeat events cannot flap selection or repeatedly
cast/cancel. Rod ownership/equipment and active-hold gates remain authoritative.

Shake now uses .8-second beats and a shrinking pixel ring meeting its target
at .55 seconds. Perfect within .085 seconds earns 2 work; Good within .20 earns
1; Early/Late earns .5. Wrong/missed beats retain progress and earn nothing.
One attempt per beat prevents spam/held keys from bypassing timing. Lower lure
still needs more work. Letter RNG remains separate from fish/weight RNG; idle
never produces a bite and there is no visible hit counter. The original vertical
reel, rarity/resilience, Ready time and boss behavior remain unchanged.

F now pulls back an active cast using the existing catch-failed rod animation
and a returning bobber, then returns to exploration after .4 seconds. This is
available before a bite and during regular bite/reeling. Empty casts keep bait
and do not roll fish; bait already spent at a bite remains spent. Retrieval
never awards a catch/index entry and does not open a retry/result popup.

Executed: **139 tests passed**. Updated timing regressions prove Perfect finishes
in fewer presses and less time than Good/Early/Late, wrong inputs cannot gain a
second attempt, help freezes beat timing, and lure/letter RNG/capture rules remain.
Five new retrieval/UI checks cover empty-cast RNG/bait preservation, F animation/
return/recast, hooked retrieval without refunds/rewards, repeat-safe hold/stow
and utility preservation, and compact-card text bounds across every region.

Native Windows checks exercised Early/Good/Perfect keyboard/mouse ratings,
empty and hooked pull-back, pause, bite/Ready and four rod/bait combinations.
Viewed menu, compact HUD, ring, Perfect feedback and pull-back captures in
`artifacts/timed-shake/`. The full girl/seed-733 playthrough again completed
all five indices, all 31 discoveries, both Serpent phases, loss/re-hook, Victory
and a revisit with the timed shake enabled. Test saves stayed isolated; no save
schema, external artwork or vertical reel balance changes were introduced.

## Follow-up — four five-day seasons and discovery-based fish preferences

Spring, Summer, Autumn/Fall and Winter now rotate every five game days, forming
a 20-day year. The bottom season calendar uses flower/sun/autumn-tree/snowflake
symbols, names the next season and keeps the game-time countdown. The global
calendar applies in the fixed-night Abyss too; its calm/night environment stays.
Weather remains random per saved adventure seed, with season-specific weights
and all four weather types possible throughout the year. Existing saved days
map directly to the new cycle; no save fields or migration were added.

Authored a preferred season, preferred time, preferred weather and unique short
discovery clue for each of the 31 species, alongside existing preferred bait.
Runtime data loading and the asset/database audit validate the new metadata.
Uncaught index rows contain only their silhouette, Uncaught status and clue.
Exact bait/time/season/weather, weight and gear/spot details appear only after
capture and remain after selling. Bait-shop attraction lists and guide/shore
prompts were also checked to avoid revealing uncaught preferred-bait pairings.

Matching preferences multiply bite-selection weight: bait x3, season x2, time
x1.5, weather x1.5; all four combine to x13.5 before existing luck modifiers.
Nonmatches have multiplier 1, with original base weights preserved. Regular
eligibility retains region/spot/capacity, and boss readiness retains progression,
exact rod, capacity and spot; the old day/night exclusion is now a bonus. Every
fish remains selectable outside its preferences when these core gates allow it.
Final probabilities still depend on the competing pool. Pity, storage, bait
consumption, timed shake, original vertical reeling and boss battles remain.

Executed: **146 tests passed**. Seven new regressions cover independent/stacked
odds, nonmatch baseline, every regular fish across all four seasons/weathers and
both times, legendary multipliers/core gates, live condition forwarding, all 31
authored clues/preferences, discovery reveal boundaries and selling/spoiler-free
bait information. Existing tests now verify every five-day boundary, the 20-day
year, seeded seasonal weather, global Abyss calendar and time as a bonus.

The asset audit decoded 762 images/previews and 38 audio files with no errors.
Native Windows verification captured all season icons and the day-5/day-6 rollover,
unknown regular/legendary clues, a spoiler-free bait shop, a real capture revealing
preferences and a second actual capture with no preferences matching (multiplier
1). Selling preserved the discovered information. Viewed these captures in
`artifacts/season-preferences/ui/` for readable, aligned and nonoverlapping text.

The full girl/seed-733 playthrough again completed all five regional indices,
all 31 discoveries, both Serpent phases, a real loss/re-hook, Victory and a
revisit with the new weighted preferences enabled. All verification used isolated
saves; the existing player adventure was not replaced.

## Follow-up — island selection on the main and pause menus

Added Islands to the main menu and exploration Menu/Esc pause screen. Both use
the existing island selector, now titled Select island and showing ??? for locked
destinations. Main-menu preview uses saved progress or an unsaved starter profile.
On first play, choosing Balaring leads to character selection before creating a
save. A saved current island resumes the same position; another unlocked island
travels with the existing character, gear, gold, collection and unlocks intact.
The Abyss equipment gate and atomic-save rollback still apply. Successful starts/
travel leave a single active root state. Cancelling preview leaves saves unchanged.

Pause can open the selector during exploration; choosing the current island
resumes the shore, while choosing another travels normally. Travel is disabled
during fishing/boss encounters, with a return-to-shore hint. The main menu's
six/seven text actions and pause menu's six buttons were spaced to fit cleanly.
M continues to open the selector directly from exploration.

Executed: **152 tests passed**. Six new tests cover first-play preview/lock/cancel/
character creation, same-island resume, unlocked saved travel, write-failure
rollback, the final-island rod gate and exploration versus active-cast pause
behavior. Native Windows mouse/keyboard verification exercised both menu entry
points, refused a locked island, started an angler and travelled between Balaring
and Banago with prepared progress preserved. Viewed fresh/saved menus, selector
and pause captures in `artifacts/menu-islands/` for readable, aligned controls.

The release check resumed an old completed save, verified one-time rewards and
all help/menu screens, caught a fish and sampled all five shores plus 300 reel
frames below 16.7 ms (maximum 8.671 ms). Test saves were isolated. No player save,
artwork, fishing mechanics or progression rules were replaced.

## Follow-up — bare bottom-right status icons

Removed the slot/button backgrounds around the season, weather and clock icons.
The cached glyphs now draw directly over the scene, retaining the same invisible
26-pixel hover/click targets, H cycling and readable detail tooltip. Hotbar slots,
season/weather behavior and the icons themselves stay unchanged.

Executed: **24 existing HUD/readability tests passed**, plus native Windows
Bag/HUD verification of hover/click/H details and season rollover. Viewed idle
and season-hover captures in `artifacts/bare-status-icons/` to confirm the three
controls have no surrounding boxes and their tooltip remains separated from the
hotbar. No gameplay or save changes.

## Follow-up — remove Put away from the equipment Bag

Removed the rod tab's Put away action. Its footer now contains only Equip rod
and Back, automatically spaced across the existing action row. Slot 1 remains
the hold/stow toggle; bait actions remain separate. Old saves with no equipped
rod still load safely and require equipping an owned rod before casting.

Executed: **30 existing equipment/HUD/readability tests passed**, including
equipping, failed-save rollback, legacy unequipped-rod handling, button bounds,
hold/stow behavior and actual casts using the saved gear. Native Windows checks
confirmed the removed action, slot-1 stowing/cast blocking, rod/bait switching
and reeling. Viewed `artifacts/bag-no-put-away/05-bag-rods.png` to confirm the
two remaining controls are aligned and readable. No asset or save changes.

## Follow-up — island map and current character marker

Replaced the selector's destination cards with the existing island sprites over
an ocean map and dotted travel route. The saved boy/girl character stands on the
current island; a separate gold outline highlights the selected destination.
Highlighting another island never moves the current-location marker. Locked
destinations keep generic silhouettes, question icons and ??? labels. Existing
main-menu, pause-menu, M shortcut, travel gates and save handling remain intact.

Executed: **152 tests passed**. Native Windows verification passed for first-play preview, locked destinations,
character selection, travel through both menus, progress preservation and the M
shortcut. Captures in `artifacts/island-map/` include fully unlocked routes and
the character on each bottom-row island. Viewed these for readable names, marker
placement and separated controls. The existing same-island resume test now also
checks the saved girl's sprite and marker position independently of selection.
All verification uses isolated saves and the original asset library.

## Follow-up — prevent F from pulling back a hooked fish

Retrieval now accepts only casting and shaking, before a bite. F is ignored at
the bite prompt, during the centered Ready pause and throughout active reeling.
Removed the pull-back hint after a bite and clarified the controls help. Empty
casts retain the existing retrieval animation and preserve bait. The approved
vertical minigame and boss encounter rules are unchanged.

Executed: **153 tests passed**. Regression checks cover unchanged session/RNG/
progress when retrieval is refused, actual F presses and repeats at bite/Ready/
active reel, continued reel movement, and F ignored across all six boss entries.
Native Windows verification passed with four rod/bait combinations, retaining
empty-line retrieval, timed shake input and pause behavior. Viewed bite/reel
captures in `artifacts/committed-fishing/` for readable prompts and alignment.
Verification used temporary saves.

## Follow-up — player visibility in front of merchant stalls

The opaque fish-stall counter was rendered over the player, hiding the character
along the walk lane in all five regions. World drawing now places NPCs behind
the counter and the player in front, followed by the existing lighting/weather.
Original stall art, merchant positions, walk bounds and interactions remain.

Executed: **154 tests passed**. The new pixel regression reproduced the hiding
before the fix, then verified every opaque character pixel at five positions
around each regional stall for both characters, idle and walking both directions
(150 cases). The layer check also retains the merchant-behind-counter ordering.
Native Windows verification walked both characters past every stall with their
held rods and opened merchant dialogue and the Sell fish interface. Viewed the
contact sheet and captures in `artifacts/merchant-visibility/` to confirm visible
characters and readable interaction prompts. All checks used temporary saves.

## Follow-up — explain bait purchase restrictions

Mystic Bait remains available from Level 4 shops under the existing progression
rules. Locked bait rows now state their minimum shop level and the selected
locked row retains a gold outline. The detail panel and footer explain the lock
before purchase. Mouse and keyboard failures use shared purchase validation,
distinguishing shop-level restrictions from the exact gold cost for one/five bait.
Changing list selection clears stale notices. Prices and progression are unchanged.

Executed: **157 tests passed**. Three new regressions cover the 1,266 G/Level 1
Mystic Bait case, disabled mouse and Enter/X attempts with no charge/save creation,
Level 4 buying five and equipping with persistent state, failed-save rollback,
and specific insufficient-gold feedback. Native Windows checks passed; viewed
locked/available/purchased/equipped/poor captures in `artifacts/bait-shop-feedback/`
for readable details, gold selection and separate footer/control areas. Test
progress and saves were isolated.

## Follow-up — hide bait unavailable in the current island's shop

Bait-shop rows now contain only stock sold at the current island's level. The
filter runs before descriptions and item images are constructed, so unavailable
bait has no row, details or selectable position. Counts are 5/6/7/8/8 across the
five regional shops. Having insufficient gold leaves otherwise available stock
visible with the existing precise cost message. Owned advanced bait remains in
the Bag and equipped when returning to earlier shops; purchase gates are intact.

Executed: **158 tests passed**. Updated regional-stock regressions cover all five
shops, zero-gold visibility, bounded keyboard navigation, unchanged progress when
browsing, and earlier-island stock versus owned/equipped advanced bait. Level 4
purchase/equip, save rollback and insufficient-gold checks still pass. Native
Windows verification exercised every regional list and Level 4 buying/equipping;
viewed captures in `artifacts/bait-shop-stock/` for correct counts, no locked rows
and readable controls. All verification used temporary saves.

## Follow-up — active bait label and depletion popup

Added small outlined text immediately below Inventory and above the hotbar,
showing the equipped bait name and remaining quantity. Inventory moved slightly
up to give both text lines their own space. The label reads live inventory and
shows Bait: None when unequipped/depleted. The last-bait bite triggers one brief
Out of [bait] popup with a Bag hint. It does not pause or intercept hooking/reeling;
boss fights use a compact popup below their header, clear of arena/controls.
The four-second timer freezes with pause/help. Other owned bait is not auto-equipped.

Executed: **161 tests passed**. Three new checks cover all eight bait labels and
layout bounds, real last-bait use/save/reset, exactly one popup, hook/Ready/reel
continuity, pause/expiry, and no false alerts for unbaited casts, remaining stock
or empty-line retrieval. Native Windows checks exercised all labels and real
regular/Ancient Catfish bites, hooks and notification continuity. Viewed the
captures in `artifacts/bait-hud/` for clear inventory/bait/hotbar spacing and popup
placement in Ready and boss battle. All verification used temporary saves.

## Follow-up — direct season/time symbols and tighter status spacing

Removed the calendar frame from season symbols and replaced the clock face with
the existing sun/moon art, following the current scene's day/night phase. Seasons
show the existing flower/sun/autumn-tree art and the cached winter snowflake,
without a calendar or button background. The three status targets now occupy
60 pixels instead of 90, with four-pixel visible gaps between 16-pixel icons.
Hover/click/H details, tooltip placement and live seasonal rollover remain.

Executed: **31 existing HUD/readability tests passed**, including compact target
bounds, separate hitboxes, hover/H details and season changes. Native Windows
Bag/HUD verification passed for mouse interaction, rollover, pause, equipment and
actual casts through Ready. Viewed idle, summer hover and reel captures in
`artifacts/compact-status-symbols/` for bare symbols, tight spacing and separation
from the bait text/hotbar. All verification used temporary saves.

## Follow-up — stronger lure scaling, circular shake and random beat timing

The five-point lure buckets could give adjacent rods identical shake work, and
two-work Perfect hits further hid small upgrades. Replaced that scaling with a
continuous quadratic reduction using combined rod/bait lure, with a two-work
minimum. The circle now surrounds a round letter keycap with matching circular
mouse targeting. Every new letter samples its own .42–.72 second ring target,
followed by .25 seconds of feedback. Perfect/Good accuracy windows and grade
credits remain unchanged, so faster rods reduce work without tighter accuracy.
The fish RNG remains independent, idle never creates a bite, and the approved
vertical reeling mechanic is unchanged.

Executed: **164 tests passed**. New regressions exercise all 16 rods at identical
Perfect/Good/Early input quality, variable timing with full accuracy windows and
circular hit detection. Existing checks retain pause/held-key guards, bait use,
fish RNG independence, retrieval restrictions and boss hooks. Native Windows
comparisons with the same timing seed measured cast-to-bite times of 6.283 s
(Wooden, 8 Perfect taps), 4.683 s (Copper, 6), 4.000 s (Harbor Master, 5), and
1.500 s (Abyssal, 2). Worm shortened Wooden to 5.433 s/7 taps. These are controlled
comparisons, not fixed timers; timing grades and randomized beats affect duration.
Viewed circular/Perfect/Ready captures in `artifacts/lure-circle-shake/` and
verified native mouse/keyboard, random prompts, bait saving and pause. All saves
used for verification were temporary.

## Follow-up — hide empty bait text and compact the notification

The equipped bait name/count now sits above Inventory; it disappears completely
when no bait is selected or the last bait is consumed. Inventory remains just
above the hotbar, with separate label/hitbox spacing. The depletion popup is now
one 8-pixel text line in a 120x20 panel (120x18 during bosses), removing the extra
Bag hint. It retains its four-second duration, pause behavior and no input blocking.

Executed: **164 tests passed**. Updated HUD checks cover all eight names/counts
above Inventory, hidden empty labels and zero-size bounds, readable full depletion
messages and reduced popup area. Native Windows checks passed for equipped/empty
HUD, real last-bait regular and boss hooks, pause and expiry. Viewed captures in
`artifacts/compact-bait-hud/` for clear text order, absent empty-bait text and the
smaller popup beside the hotbar. All verification used temporary saves.

## Follow-up — Balaring boss location and compact catch results

Read-only inspection of the player's saved Balaring profile found Harbor Master
Rod, Worm and all five regular discoveries, but x=641.505 lies on Harbor Pier
(regular zone 586–706). Ancient Catfish requires legendary_pier at 710–754.
Added a direction hint for ready players at regular spots. Boss odds, requirements
and bait preferences are unchanged; no player position or saved progress was edited.

Catch results now show name, kg, rarity and actual cast bite probability as plain
outlined text below Menu. The probability is sampled from the same conditions,
bait/luck, pity and gated boss/ordinary branch as the selected fish, before those
values change. Repeat catches retain the rod-pull reveal, then automatically return
to shore with a seven-second summary. Only new discoveries open the reduced
200x96 New fish / New to bestiary popup, with the original fish sprite and a
separate summary above it. Existing awards, bag limits and permanent discovery
saves are preserved, and boss captures retain their encounter probability.

Executed: **169 tests passed**. Five new regressions cover the wrong/right Balaring
pier, regular and legendary probability snapshots including spent bait, discovery
versus repeat behavior and single saves, compact popup/header bounds for all fish,
and the 100% pity pool before discovery. Updated existing catch/bag checks for the
new presentation. Native Windows verification caught the same fish twice, clicked
the compact first-discovery popup, confirmed automatic repeat return/expiry, and
hooked Ancient Catfish through the legendary pier after refusing it at the regular
pier. Viewed `artifacts/catch-results/` for compact layout, separated summary,
repeat results without a modal, and readable direction hints. All verification
used temporary saves.

## Follow-up — one-line catch summary

Replaced the three-line result under Menu with one small background-free row:
fish name, original fish picture, kg and rarity. Removed visible field labels
and percentage. The row uses the crisp 8-pixel font, an 18x10 fitted existing
sprite and six-pixel gaps, centered below Menu. Discovery popup, repeat-catch
return, seven-second expiry, saved awards and underlying probability rules remain.

Executed: **42 catch/gameplay/readability tests passed**. Updated checks verify
one baseline, correct name/picture/kg/rarity ordering, intact picture pixels,
bounded results for every species and no field labels/percentage. Native Windows
verification passed for new/repeat catches, small popup interaction, single saves,
expiry and regular versus legendary boss waters. Viewed captures in
`artifacts/one-line-catch/` for the small inline row and separation from Menu and
the discovery popup. All verification used temporary saves.

## Follow-up — retain catch percentage in the single row

Restored the actual cast bite percentage after rarity while preserving one small
line: name, existing fish sprite, kg, rarity, percentage. No field labels or extra
rows were added. The percentage uses the previously captured pre-consumption odds.

Executed: **42 catch/gameplay/readability tests passed**, including percentage
formatting/order and full-row bounds for every species. Native Windows catch
verification passed; viewed `artifacts/one-line-catch-chance/` to confirm the
percentage fits on the same baseline. All verification used temporary saves.

## Follow-up — smaller equipped-bait text

Reduced only the equipped-bait label from the 5x8 Spleen strike to the native
4x6 X.Org Misc Fixed strike, keeping its outline, centered position above Inventory
and hidden-empty behavior. The unmodified font and public-domain notice are
bundled with provenance/hash notes and game credit. No downsampling or smoothing
is used; the existing Spleen text sizes elsewhere remain.

Executed: **169 tests passed**. Existing checks now confirm the bait font is smaller
than Inventory, all eight labels fit and use it, and its rendered alpha remains
crisp. Native Windows bait-HUD checks passed for labels, empty/depleted state,
regular/boss hooks, pause and expiry. Viewed Worm and Mystic Bait captures in
`artifacts/smaller-bait-text/` for readable smaller lettering and clear spacing.
All verification used temporary saves.

## Follow-up - random boss attack layouts and Serpent sequences

Regional bosses keep their established attack identity while choosing random
drop positions/timing, adjacent safe-tile routes, pulse origins, stop/move rules
and charge lanes. Charge lanes avoid immediate repeats and electric cues allow
short doubles instead of fixed alternation. The Serpent randomly selects rain
or pulse in phase one, limiting runs to two; phase two shuffles electric, charge
and grid, with no duplicate order or immediate boundary attack. Warning durations,
damage, resilience, reel penalties, capture gates and return-to-fishing behavior
remain unchanged. Rendering and collision share one stable per-round plan.
Grid warnings start at the hook's current tile, including after other shuffled
phase-two attacks, and subsequent regional grid targets are adjacent.

Executed: **184 tests passed**, including seven new randomness regressions.
Checks sample all six bosses across 24 seeds, 100 adjacent grid routes, stable
render/collision plans, warning/active agreement, phase-two grid reanchoring,
Serpent sequence variety and independence from global fish RNG. Native Windows
girl/seed-733 input playthrough completed all 31 discoveries, five indices, six
bosses, both Serpent phases, an intentional final escape/re-hook, Victory and
return travel. Viewed coral and phase-two battle screenshots for readable cues
and instruction text. Captures and report: `artifacts/random-bosses/playthrough/`.
The pilot now reads the actual encounter plan and seeds boss randomness at
construction for reproducibility; no catches, rewards or battle wins are granted.
All verification used isolated temporary saves.

## Follow-up - seasonal environmental art and material detail

Added cached seasonal/wet/night variants over the approved regional maps:
spring flowers and fresh greens, summer vegetation, autumn amber foliage and
falling leaves, cooler winter materials and stronger frost in Patag. Existing
barrels/crates add village detail. Windows turn warm at night, existing lanterns,
braziers and crystals gain restrained local glows, and water has subtle shimmer.
Drizzle darkens surfaces and adds land puddles/water ripples; fog now visibly
drifts. Sparse petals/fireflies and Abyss motes use private deterministic seeds
and saved effect time. The Abyss keeps its fixed-night setting.

Balaring's rod-shop sprite received a built-in image_gen detail edit, normalized
to its original 112x106 size, original palette and exact alpha mask. The original
PNG and all map coordinates remain unchanged. Source, final asset and exact
generation prompt are documented in `artwork/ART_POLISH_NOTES.txt`; runtime asset:
`assets/environments/balaring_harbor/enhanced/buildings/rod_shop_detail_v4.png`.
All other details reuse existing game art. The existing V4 UI, player layering,
vertical fishing mechanics, progression and save format remain intact.

Executed: **177 tests passed** (including five new environment-art regressions).
The decoding audit checked 763 images and 38 audio files with no errors. Native
Windows rendering covered 60 regional village/pier views across seasons, time
and weather, plus the fixed-night Abyss. Highest scene mean was 6.927 ms and
highest sampled frame 10.118 ms, below the 16.667 ms 60 FPS budget on this machine.
Viewed native spring, autumn-night, Patag winter-fog and active-reel captures.
Prepared fishing checks cover nine species, positive/zero penalties, Ready,
both facings and boss reels. The full girl/seed-733 input playthrough completed
all five indices, 31 discoveries, six bosses, both Serpent phases, intentional
final loss/re-hook, Victory and return travel. These are scripted checks, not
human difficulty or audible-quality playtesting. Reports/screens are under
`artifacts/environment-polish/`; all verification used isolated temporary saves.

## Follow-up — individually authored fish penalties, including zero

Replaced the rarity-wide penalty table with `progress_speed_penalty_pct` on all
31 fish and matching boss profiles. Values follow authored game difficulty and
fish behavior. Nine species have no extra penalty: Sardine, Anchovy, Clownfish,
Butterflyfish, Coral Jellyfish, Moon Sardine, Cavefish, Ashfish and Shadow Bass.
Examples across rarity boundaries include common Silver Carp 15%, epic Golden
Koi 18%, rare Red Snapper 28%, epic Void Angler 52% and Ancient Catfish 35%.
Boss values are individually authored and carried into their actual reels.

Zero-penalty fish show no vertical penalty label or blank side column; they use
the original 40x108 frame. Penalized fish retain the vertical percentage and
54x108 combined bounds. Movement, resilience, Ready pauses, bite preferences,
weighted selection, catch results and saves remain. These are game-balance
profiles, with no claim that the percentages are biological measurements.

Executed: **172 tests passed**. Updated gain tests cover every fish's explicit
value, rarity-independent penalties and zero defaults; rendering checks cover
all species with and without side labels. New validation checks reject invalid
metadata and mismatched boss profiles. The project audit found no errors.
Native Windows prepared previews in `artifacts/species-penalties/ui/` include
common/epic zero-penalty fish, varied positive penalties, both sides, Ready and
boss reels. Viewed zero-penalty Sardine/Coral Jellyfish and Golden Koi captures
for clean bounds and readable text. A full girl/seed-733 input playthrough
completed all 31 discoveries, five indices, six bosses, an intentional final
loss/re-hook, Victory and return travel (`artifacts/species-penalties/playthrough/`).
All verification used temporary saves.

## Follow-up — smaller Inventory shortcut and tighter caption spacing

The Inventory shortcut now uses the same crisp native 6-pixel font as equipped
bait. Both labels sit closer to the hotbar, with compact, separate text/hitbox
areas and two-pixel separation. Plain text, backtick behavior, mouse opening and
hidden-empty bait behavior remain; no other text size or hotbar geometry changes.

Executed: **37 HUD/readability/equipment tests passed**, including font selection,
all bait names, spacing bounds and mouse inventory access. Native Windows HUD
verification passed for bait labels, empty state, regular/boss fishing, pause and
expiry. Viewed equipped/unbaited captures in `artifacts/compact-inventory-caption/`
for the smaller caption and reduced vertical gaps. All saves were temporary.

## Follow-up — stronger rarity difficulty and vertical progress-speed penalty

Rarity now reduces catch-progress gain by Common 10%, Uncommon 25%, Rare 40%,
Epic 55% and Legendary 65%, applied to the existing difficulty-based baseline.
The actual percentage is displayed as crisp vertical text beside the original
V4 lane/meter, including Ready and boss reels. The label sits away from the player;
combined bounds account for its 14-pixel side column, preserving edge clamping,
prompt separation and tooltip clearance. No second gameplay meter was introduced.

Rarer fish change targets more frequently and move more actively. Turn frequency
and top speed are tuned independently so darting late bosses remain controllable
with their required rods. Resilience still calms both movement and turns and
reduces loss outside the target; control still affects green-bar height. The
one-second Ready pause, smooth acceleration/substeps, bite odds, catch results,
bag limits and saves remain intact.

Executed: **171 tests passed**. Expanded rarity checks validate the displayed
penalty against actual gain; new regressions count real target changes by rarity/
resilience and verify vertical label alpha, caching, both sides and screen edges.
Native Windows prepared previews cover every rarity, Ready/active states, both
facings, time details and a boss reel in `artifacts/rarity-penalty/ui/`; viewed
Rare/Epic/boss captures for readability and no overlap. Three deterministic
balance samples per boss confirmed captures with the required rod. The complete
girl/seed-733 new-save input playthrough passed all five indices, all 31 species,
both Serpent phases, an intentional loss/re-hook, Victory and return travel with
the harder rules (`artifacts/rarity-penalty/playthrough/`). UI fixtures grant no
saved rewards; the earned playthrough uses actual casts, catches and purchases.
All verification used temporary saves.

## Follow-up - island-specific scenery details in the existing art style

Added 42 curated placements in `data/island_details.json`, reusing the existing
native-size regional/shared PNGs. Balaring has a visible fish-drying rack, basket,
lifebuoys and shoreline shells; Banago has extra dock cargo, shell clusters and
coral; Sipalay has moon flowers and lily patches; Patag has ferns and crystal
beds; Mambulac has broken pillars, rubble and a dead tree. The Abyss has smaller
crystals and seaweed clusters. No new sprites were generated or source PNGs
modified for this pass. Original layouts, silhouettes, palette style, landmarks,
movement bounds, fishing zones and V4 UI remain intact.

Detail sprites load once and draw before NPCs/player, in back or ground layers.
They share existing wet/seasonal material variants and night lighting, including
subtle moon-flower/crystal glows. Their placement is decorative and introduces
no collision or interaction blockers.

Executed: **184 tests passed** and the audit decoded 763 images and 38 audio
files with no errors. Native Windows verification captured 60 regional views
across seasons, weather and time, plus the fixed-night Abyss. Highest scene mean
was 7.539 ms; highest sampled frame was 15.533 ms on this machine. Inspected all
five full-island after views and village/day/night/winter examples; adjusted the
drying rack to remain visible in front of the existing net. Native fishing UI
checks passed for nine species, both facings, Ready, varied penalties and boss
reeling; viewed an active reel for text/player clearance. Captures, before/after
panoramas and reports are in `artifacts/island-details/`. All checks used isolated
temporary saves and did not modify the player's adventure.

## Follow-up - six seasonal weather states and visible effects

Added Clear, Raining, Cloudy, Storming, Thunder and Foggy weather, with distinct
cached bare HUD icons and readable tooltip/index names. The existing five-day
Spring/Summer/Autumn/Winter cycle, 30-minute day and six-hour weather rolls remain.
All six states have positive seasonal weights in every shore; Patag retains more
fog and the Abyss retains fixed-night/clear waters. Internal drizzle/fog IDs remain
compatible with authored fish preferences. Storm/thunder do not lock out fish.

Effects include moving pixel cloud cover, layered drifting fog, rain/ripples,
denser wind-driven storm rain, wind streaks and occasional single soft lightning
bolts/flashes. Lightning timing derives from saved effect time and is deterministic;
the world-only flash is capped at alpha 35. All precipitation wets the existing
materials; winter Patag includes sleet. Seasonal petals/leaves sway with the wind.
Fixed particle motion avoids position jumps as effect strengths blend. UI and
the original vertical fishing bar draw after all weather, preserving readability.
Quiet audio settings remain unchanged; birds/crickets no longer play in storm or
thunder conditions. No new image/audio assets were generated.

Executed: **190 tests passed**, including six new weather regressions for
seasonal availability, independent RNG, blended strengths/wetness, deterministic
animated effects, bounded single lightning events, six unique icons/readable
labels, HUD protection and winter precipitation. Expanded fish eligibility tests
cover all six weather states. Asset decoding audit passed with no errors.
Native Windows previews cover all six states in every region, 60 village/pier
views plus the fixed-night Abyss. Highest scene mean was 6.266 ms; highest sampled
frame was 14.204 ms on this machine. Captured real lightning peaks and inspected
storm/thunder/fog plus fishing-bar/tooltip clearance in all six weather states.
Nine species/boss prepared reel checks passed. Full girl/seed-733 actual-input
playthrough reached all 31 discoveries, five indices, six bosses, both Serpent
phases, intentional final escape/re-hook, Victory and return travel. Reports and
screens are in `artifacts/six-weather/`. All checks used isolated temporary saves.

## Environmental depth pass - Balaring review, then all regions

Inspected existing sky/tile/prop artwork, per-map surface types and the actual
HarborWorld render order. Initial findings included baked stationary landscape
layers, plants whose opaque feet crossed dock tiles, near-duplicate grass,
support columns through boat hulls, tiny dirt pads hanging under Banago's pier,
a suspended Patag stone, detached cargo and sparse legacy lily icons that read
as loose blocks. Balaring was built and inspected in the actual engine first
(`balaring-review/` and `balaring-approved/`); only after that review was the
same system applied to the remaining shores and the Abyss.

The pass retains 480x270 rendering, nearest-neighbor scaling, original character
sprites/proportions, V4 UI and the original regional palette/landmark identities.
Existing celestial sky, clouds and regional landscape silhouettes were separated
into reusable background PNG layers. Far/mid/near layers scroll at .12/.23/.36 of
camera speed; clouds use .04 plus gentle drift. Geometry and connected facets/
trunks stay fixed across day/night palettes. Cached mirrored strips close seams.
An initially expensive all-layer RGBA blend was profiled and replaced with fast
color fading on fixed landscape masks; only cloud alpha requires premultiplication.

Added native roots, moss, grass-edge variation, embedded stones, sparse world-space
soil bands, shore corner variants, dock braces/joints and seabed patches. Tile-alpha
land/solid/water masks keep soil detail and rooted vegetation off planks and allow
water effects beside narrow support columns. Plant feet are moved to valid soil
or removed when no nearby rooted placement exists. Banago's palm is retained on
the main shore and its cargo rests on the ground. The old small dirt pads become
continuous concrete pier art. Decorative boats remain non-playable, with one-pixel
bobbing, mooring posts/ropes, ripples and cleared support columns beneath hulls.
Water has subtle boat/light/rock/post reflections, shoreline foam, underwater fish
silhouettes and low foreground reef plants/rocks. Cached native frames animate
vegetation and waterfalls; birds and existing night motes/fireflies remain light.
Lamp light flickers gently. A small stone ledge visually supports the Abyss's
existing fixed-position angler without changing its controls or fishing zone.

All six source map snapshots and original extra placements are retained under
`artwork/source/maps_before_depth/`. The original source PNGs remain intact;
306 additional native PNG layers, details and frames live under the modular
regional `depth/` folders. The Pygame-only build tool and manifest record assets,
repairs and preserved fields. No generated full landscape or new external image
service was used. Exact world sizes, spawn/NPC/walk coordinates and fishing-zone
IDs/coordinates/requirements match the snapshots. Fishing, vertical reeling,
rods, weights, bait, bosses, inventory, progression, save schema and UI controls
were not changed.

Executed: **195 tests passed**, followed by **45 final targeted tests** after the
last placement repairs. Five new regressions cover preserved gameplay fields,
continuous walk surfaces, soil-rooted decorations, boat/support clearance,
tile-alpha water masks, detail masking, parallax, stable phase silhouettes,
anchored animation roots and cached rendering. The decoding audit checked
1,069 images (1,014 assets plus 55 previews) and 38 audio files with no errors.
Native fishing previews passed nine species/boss cases and all six weather types;
checked penalty text, Ready pause, player and tooltip clearance. A complete
girl/seed-733 actual-input journey reached all 31 discoveries, five completed
indices, six bosses, both final phases, intentional loss/re-hook, Victory and
return travel. No gameplay rewards were granted by that journey.

Final native Windows UI-free previews use actual GameApp/HarborWorld/player
updates: 600 frames per region, exported as 15 FPS animated PNGs, plus native
day/sunset/night village/shore views. Inspected all regional views and the corrected
Abyss footing. UI hiding exists only in this inspection tool; normal game UI
remains visible. Walk-through means were 2.0-2.6 ms and 95th percentiles 2.9-6.3 ms;
individual reports retain cold/cache and concurrent-QA outliers (up to 24.8 ms).
The final dedicated 60-view weather benchmark measured highest scene mean 8.070 ms,
highest scene p95 11.705 ms and maximum frame 13.473 ms against a 16.667 ms budget.
This establishes sampled performance on this machine, not a hardware-wide guarantee.

Deliverables: `artifacts/environment-depth/final/level_01/walkthrough.apng`,
the other regional preview folders, `final/regional-gallery.png`,
`environment_depth_manifest.json`, `audit-final.json`, `weather-final/results.json`,
`fishing/results.json`, `playthrough/results.json` and `summary.json`.
All runtime verification used isolated temporary saves; the player's adventure
was not loaded or overwritten by these tools.

## Follow-up - slower economy and ordered island rod purchases

All purchasable rod prices were doubled; the free starter and final reward remain
unchanged. No rod stats/capacity, fish sale values, bait prices, boss rewards or
fishing rules were altered. Regional shops now require every lower-tier local
shop rod before a new higher-tier purchase. Balaring therefore requires Copper
before Harbor Master; Banago requires Reef then Coral then Tidal, and the same
tier order applies to the other islands. Previous-island rods do not substitute
for local prerequisites. Owned rods remain usable, including valid legacy saves
that previously skipped tiers. Existing gold/progress is not reset or migrated.

The authoritative economy service validates prerequisites before charges or
saving. The V4 shop sorts rods by tier, dims locked rows, displays the first
missing rod and price, and disables its purchase action. Enter and direct service
calls enforce the same gate. Saved purchases unlock the next row immediately;
failed saves roll back money, ownership, equipment and the implied unlock.

100 deterministic financial samples, with successful regular reels, no bait,
sale after every catch, tier-order purchases, alternating day/night and immediate
boss wins, gave median successful regular catches by island of 31/45/42/39/52,
versus 20/20/23/20/25 under previous prices. Median total was 210 versus 108.
These are financial pacing samples, not measured human play time or difficulty.
The original report and rod prices are retained under `artifacts/economy-balance/`;
the current `balance_report.json` records the new assumptions/results.

Executed: **201 tests passed**. Six new regressions cover all local tier chains,
wealthy skip attempts, missing first tiers in legacy profiles, local-vs-previous
island ownership, failed saves/insufficient gold, legacy equipment and actual
keyboard/mouse shop input. Updated prior price fixtures retain transaction tests.
The asset decoding audit passed with no errors. Native Windows previews verified
locked/latest and sequential saved purchases in all five shops; viewed Banago and
Mambulac locked/unlocked screens for readable prices, details and footer messages.
An earned-shop test caught/sold fish to pay the actual Copper price, then bought
and equipped bait. The full new-save girl/seed-733 input journey reached Victory,
all 31 species and five indices with regular catch counts 36/36/44/36/55, plus
actual legendary fishing, both Serpent phases and an intentional final escape/
re-hook. No currency or purchases were granted in the earned journey. All checks
used isolated temporary saves. Reports/captures are in
`artifacts/economy-balance/{shop,earned-shop,playthrough}/` and `pacing.json`.

## Follow-up - screenshot placement fixes, foreground occlusion and local-time menu

Reviewed the six user screenshots against the native sprites, map placements and
render order. Mangrove prop roots were too wide/angular, several lamp posts
overlapped arrow signs, the waterfall animation mistakenly treated gray rock as
water, and cliffs painted over bridge/water tiles looked suspended. Original
foreground handling also forced every walking character above near props.

Simplified the mangrove's lower trunk/roots while preserving its native canvas,
canopy and palette. All shores now use compact regional signs and curated,
separated lamp positions; the port uses its beacon instead of extra end lamps.
Reduced overlapping ground boulders. Connected waterfall banks extend to the
submerged foundation and draw in a landscape layer behind earth, water and bridge
tiles. Their stream meets a small animated river splash; only actual aqua pixels
receive flow highlights, eliminating the grid of dots on stone.

Explicit near occluders (tree trunks, lamps, gazebo posts and shore boulders) draw
after actors, so they correctly hide character pixels. Stall counters retain
their separate lane, preventing accidental counter clipping. Updated the previous
always-visible actor regression to distinguish intentional near-prop occlusion;
new tests also verify actual covered/uncovered pixels. Legacy region, Balaring
and fishing preview scripts now recognize landscape/occluder layers.

Lamp/brazier/beacon glow anchors derive from bright emissive sprite pixels rather
than a generic image-center offset. Night light reflections render after global
night tint, with every reflected pixel clipped to actual water; neighboring support
pixels remain unpainted. Native views show warm reflections below lamps/beacons.

The menu follows the computer's local hour: morning 06-11, afternoon 12-16, sunset
17-18 and night 19-05. All phase frames are cached. This changes the menu and
character-selection backdrop only, with no save/world-clock coupling. Weather
keeps six dedicated symbols; clear weather uses sparkles/horizon instead of the
time sun/moon. Summer uses a small palm, avoiding a second time-like sun icon.
Existing plain icon positions, hover/H details and V4 menu layout remain.

Executed: **207 tests passed**. Six new regressions cover local-hour menu selection
without game-time mutation, unique weather/time symbols, non-overlapping lamp/sign
masks, emissive glow anchors, connected waterfall/rock-safe animation, foreground
actor coverage and water-only visible night reflections. Asset audit decoded
1,079 images (1,024 assets plus 55 previews) and 38 audio files with no errors.
Native Windows inspection captured four real-hour menu cases and day/night/tooltip
views of all six regions; viewed menus, lamps, gazebo and the bridge waterfall.
Nine species/boss reel previews and all six weather/reel cases passed. The final
60-scene weather benchmark measured highest mean 6.664 ms, p95 8.898 ms and maximum
10.821 ms on this machine. Full girl/seed-733 earned journey reached all 31 species,
five indices, six bosses, both Serpent phases, intentional final escape/re-hook,
Victory and return travel. All verification used isolated temporary saves; ordered
rod buying, prices, fishing mechanics, controls and save format remain unchanged.

Captures and reports: `artifacts/placement-fixes/{native,balaring,patag,fishing,
weather,playthrough}/` and `audit.json`. Original source sprites remain available;
new native variants and animation frames are recorded in the environment manifest.

## Sky cutout follow-up

The reported bowl-shaped cloud and diagonal sunset fragment were clipped sky
objects extracted from the flattened Patag mountain image. The builder now reuses
their intact native copies from the existing Banago sky, keeping regional colors.
Minor rock/window accents stay attached to the landscape; hidden mountain bases
are completed before independent parallax scrolling. Original enhanced sources,
the fixed Abyss backdrop, UI, gameplay rules and save data are preserved.

Executed: **210 tests passed**, including new regressions for the complete 696-pixel
sun and full cloud masks, no terrain shards in the fixed sky, and filled mountain
bases. The asset audit decoded 1,079 images and 38 audio files without errors.
`tools/verify_background_layers.py` produced 64 distinct valid engine views across
all six regions, at day/sunset/transition/night and multiple valid camera positions
(the fixed Abyss uses only camera zero). Patag's restored cloud/sun, port, shores,
harbor, ruins and Abyss were visually inspected. All fixtures remain unsaved.
Evidence: `artifacts/background-layer-fix/` and its `audit.json` / `tests.txt`.

## Scenery arrangement and detail follow-up

Reviewed the existing regional sprites and real-engine views before arranging
props. Balaring's coastal house, rack, net and basket now have distinct spaces;
the basket stays on soil and one lifebuoy mounts on the bamboo rail. Tall reed
strips at village entrances became existing small native grass tufts. Removed
automatic shop-side boxes, redundant signs/rails, duplicate stone heaps and
overlapping Abyss crystals. Patag's house entrance is clear of the extra pine;
the guide-side pine and Mambulac guide-side rock sit behind the walking lane,
while the remaining explicit foreground props still cover actors correctly.

Floating lily leaves and buoy balls align with the actual waterline, clear of
support columns. Sipalay limestone and two Mambulac arches have connected,
muted underwater foundations reaching the seabed. Solid tile pixels are excluded
from those native PNGs, so terrain/decks remain in front. Added short native rock
ledges/cracks to the waterfall bank. Corrected low-valley sky-gradient sampling
which had misclassified faint Patag triangles as foreground fog. Foam, wakes and
water glints now clip each pixel to the actual water mask.

Executed: **217 tests passed**. Seven new regressions cover ground support,
mounted lifebuoys, floating-object alignment/support clearance, connected
tile-clipped foundations, water-only ripples, no Patag gradient triangles and
clear interactive NPC faces. The audit decoded 1,091 images (1,036 assets plus
55 original previews) and 38 audio files without errors. Twelve derived native
PNGs were added: three submerged foundations and nine frames for the existing
grass tuft. Original sprites remain available; the V7 depth manifest records
derived assets and placement repairs.

All six regions were rendered through GameApp/HarborWorld in 72 seasonal views
plus six normal HUD views. Village/shore/platform arrangements, autumn and winter
colors, night visibility and water reflections were inspected. All fixture
profiles were isolated and unsaved. Movement/fishing bounds, NPC coordinates,
character art, V4 UI, fishing/rod/bait/boss/economy rules and save format are
unchanged. Evidence: `artifacts/scenery-cleanup/{results.json,audit.json,tests.txt}`.

The final weather check rendered 60 seasonal/weather scenes plus the fixed Abyss.
In headless Pygame, highest mean update/render time was 4.801 ms, highest p95
7.254 ms and maximum 8.423 ms (16.667 ms is the 60 FPS frame budget). Actual player
updates walked all five explorable islands for 600 frames each, with native PNG
stills and 15 FPS animated previews under `artifacts/scenery-cleanup/walk/`.
Normal game movement and UI remain enabled; hiding the UI is inspection-only.

## Measured rendering optimization

Profiled ten isolated scenes before changing runtime code: menu, harbor, stormy
port, nighttime highlands/thunder, 1080p harbor, index, shake, vertical reel,
Ancient Catfish and phase-two Abyssal Serpent. Existing scenes already met the
60 FPS budget; profiles identified avoidable full-window allocation/copying and
Python per-pixel water queries. Fonts and gameplay rules were left intact.

GameApp now scales directly into a cached window viewport, clears only letterbox
borders, and recreates its view on resize. Explicit undersized initial windows
reuse a buffer and retain the original cropped output. The native canvas and
nearest-neighbor scaling are unchanged. Water glints use native line drawing and
a cached RGBA tile-alpha water mask instead of querying every effect pixel in
Python. Each loaded world retains one mask, about 6.2 MiB if all six are loaded;
the default 1440x810 presentation no longer creates a 4.45 MiB temporary per frame.

The benchmark uses 30 warmup frames, 180 measured frames and 60 separately
profiled frames per case, with fixed input/RNG/menu hour and temporary unsaved
profiles. In the same local headless SDL setup, measured mean update/render times
were:

| Scene | Before ms | After ms | Reduction |
| --- | ---: | ---: | ---: |
| Harbor, 1440x810 | 3.946 | 2.701 | 31.5% |
| Port/storm | 4.273 | 2.937 | 31.3% |
| Highlands/thunder | 4.550 | 3.164 | 30.5% |
| Harbor, 1920x1080 | 5.636 | 3.127 | 44.5% |
| Shake | 4.278 | 2.933 | 31.4% |
| Vertical reel | 4.688 | 3.220 | 31.3% |
| Ancient Catfish | 4.369 | 2.981 | 31.8% |
| Serpent, phase two | 3.687 | 2.269 | 38.5% |

These are CPU/render timings without a visible window, not a promise of the same
speedup on every display/device. SHA-256 comparisons match all ten native canvases
and all ten full-window outputs exactly. The unchanged 60 FPS cap, input timing,
fishing mechanics, art, weather, balance and saves remain authoritative.

Executed: **221 tests passed** in 59.022 seconds; audit decoded 1,091 images and
38 audio files without errors. Four new regressions compare original scaling
through full/letterboxed/odd/undersized windows, verify destination reuse, compare
cached water clipping with per-pixel ground truth at world edges, and compare
water glints across all six regions while forbidding Python per-pixel queries.
Reports, ten paired captures and cProfile summaries are in
`artifacts/optimization/{baseline,after}/`, plus `comparison.json`, `tests.txt`
and `audit.json`. Repeat with `tools/profile_game.py`; user saves are never used.

## Whole-game bug and loophole audit

Reviewed the application/state stack, save/settings validation, shop transactions,
rod order, inventory capacity, fishing/bait lifecycle, boss awards, island gates,
menus, input forwarding and error recovery. Reproduced eight failing edge-case
tests before fixing runtime code; the failure log is retained separately from
the final passing results.

Confirmed fixes:

- Fresh action presses are required across state changes. Held Enter can no
  longer buy extra bait, sell the next fish or start an unintended adventure;
  held Esc cannot reopen pause immediately after resuming. Navigation repeats
  and held movement/reeling retain their existing behavior. Shop shortcuts,
  including sell-all S, also require fresh presses.
- Repeated save/quit failures keep one recoverable save-error overlay, including
  when F1 help is above it. Failed writes preserve the previous file; retrying
  after recovery saves successfully. Character selection uses the same error UI.
- Overflowing sound-setting numbers and excessively nested JSON use the existing
  soft defaults instead of crashing startup. Oversized position values produce
  a failed-save result instead of an uncaught numeric exception. Invalid clocks
  are rejected before continuing into animation math; safe legacy saves remain
  compatible, with no schema change.
- Unreadable adventure files show a compact notice on the main menu while keeping
  the original. Starting a replacement adventure retains the existing broken-save
  backup behavior. The notice disappears after a valid save is available.

Executed: **230 tests passed in 60.509 seconds**, including nine new regressions
for these cases. Asset audit decoded 1,091 images and 38 audio files without
errors; the five existing merchant-under-counter anchoring notices remain
intentional. Recovery was also exercised through actual engine UI handlers,
including real simulated atomic-replacement failures; the notice and recovery
screens were visually checked for readable, non-overlapping text.

Two fresh, earned journeys (boy/seed 700 and girl/seed 733) purchased rods in order,
completed all five indices, caught all 31 species and all six bosses, escaped and
re-hooked the Serpent, completed both final phases, reached Victory, and returned
to Balaring. No gold/discoveries/wins were granted in these journeys. A separate
resume check loaded the earned girl's save, verified exactly one Leviathan Rod
and no duplicated final reward, reviewed collection/equipment/controls/sound,
checked resizing, and completed another ordinary catch with the vertical reel.

Prepared/funded stress fixtures were explicitly separate from the earned journeys.
Two input streams (seeds 20261129/20261130) ran **18,000 mixed input batches** across
all six regional fixtures, including 723 resizes, focus changes, navigation,
keyboard repeats, purchases, menus and 17 quit/menu restarts. Every live progress
object was validated after each batch, storage stayed within capacity, and saved
files remained readable. No crash or invalid live state was observed.

The real adventure save was only read for checksum/validation: it is unchanged
and valid. Art, V4 layout, fishing/boss mechanics, fish/rod/bait/economy balance,
season preferences and progression rules are preserved. These are automated
checks; human feel/balance and audible sound quality still require playtesting.
Summary: `artifacts/game-audit/summary.json`. Detailed evidence: `tests.txt`,
`reproduced.txt`, `assets.json`, `user-save-integrity.json`, and the `recovery/`,
`stress/`, `stress-second/`, `playthrough-boy/`, `playthrough-girl/`, `resume/`
subfolders. Re-run with `tools/stress_game.py` and `tools/verify_game_audit.py`.
