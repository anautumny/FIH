# Reel UI and catch-flow update

Executed 2026-11-29 with bundled Python 3.12.10 / Pygame 2.6.1.

## Behavior

- Ordinary reel targets use the dark silhouette palette of undiscovered Index
  entries. Secrets have a lavender skin and animated sparkle marker. Bosses
  have a separate muted frame and anonymous finned marker. Actual species art
  never enters the tracking UI. Panel footprint, percentage, penalty label,
  Ready pause and vertical reeling physics remain unchanged.
- Every rod can roll secrets and Trash at their existing locations. Fixed odds
  remain 0.12% per secret and 0.50% for Trash, independent of luck/preferences/
  pity. Weight is capped to rod capacity; optional species' size ranges scale
  down when capacity is below their usual minimum. Small specimens receive
  proportional sale values. Regular and boss weight restrictions remain.
- Regional bosses can bite before regular discoveries are complete and after
  capture. Required rod, capacity, spot and luck/preference probabilities still
  apply. Encounters still start by casting and hooking a legendary bite.
- Early trophies are saved without unlocking unfinished islands. Completing the
  full required index triggers Proceed / Stay here, whether its last catch is
  regular or legendary. Optional entries never count toward completion.
- Repeat victories increment discoveries. Trophy membership, milestone gold and
  reward rods are awarded once. Transactions roll back failed awards, and each
  encounter guards repeated callbacks. Save validation permits early trophies
  in unlocked regions while preserving ordered unlocks and legacy completion.
- The Sea Chart can revisit the Abyss for repeat fishing after Victory. Main
  menu Continue still resumes an earned Victory screen saved there.
- Seven hook motifs and seven landing melodies distinguish rarity by rhythm,
  register, note count and contour. A soft fibre/string snap accompanies escape.
  All fifteen new cues are cached before gameplay. Landing/snap feedback uses
  the protected channel and ducks music. Smooth tails and peak normalization
  keep the effects soft; original music, volume controls and audio remain.
- Escapes show recoiling line ends, a snap burst and "The fish got away!" above
  the player. After 0.6 seconds, the shore returns automatically with temporary
  text. Empty rolls show brief no-bite text. There is no loss confirmation menu.

## Verification

- **282 tests passed**, including nine new regressions for every optional species
  with every rod, capped weights/saves/prices, early/repeat bosses on five islands,
  rollback, last-regular completion, callbacks, Abyss revisits, marker skins,
  click-free escape and fifteen distinct cached soft cues. The final callback
  guard and legendary checks also passed a focused 16-test run.
- `tools/verify_catch_flow.py` produced **23 engine stills and four 60 FPS animated
  reel clips**. Prepared profiles/selected species are explicitly labeled fixtures;
  reels and battles run original physics with normal input pilots. Outcomes are
  not injected. Ordinary, secret, boss and escape frames were visually inspected.
- The 3 kg Wooden Rod landed Anchovy (0.30 kg), Sir Raffishington (1.69 kg) and
  Brep ni Raffy (0.35 kg), and saved catches reloaded. Secret difficulty remains
  demanding on weak gear; eligibility retains control/resilience advantages.
- Two real Ancient Catfish battles were won with **zero regular discoveries**.
  The second increased its count without another gold reward or early unlock.
  With a prepared remaining collection, landing its last regular fish through
  the actual reel saved Banago's unlock and displayed congratulations. A real
  failed reel verified automatic snap recovery.
- A fresh boy/seed-700 adventure reached Victory through actual purchases,
  catches, confirmed sales and all six bosses. All five island indexes completed;
  revisiting retained progress.
- Audit decoded **1,131 images and 71 audio files**, zero errors. Five existing
  merchant-anchor notices remain intentional stall placements.
- Release checks verified completed-Abyss replay, Continue-to-Victory, one-time
  reward, left-facing fishing, pause and UI. Local dummy-driver p95 update/render
  stayed at or below 6.95 ms over five islands plus reeling (100 island samples
  each, 300 reel samples). This is not a hardware-wide FPS guarantee.
- Real-save validation was read-only. Its modification timestamp predates this
  implementation and it still loads. It differs from the previous task's older
  snapshot, so that hash is not this update's baseline. Verification writes
  target temporary progress files.

Evidence: `artifacts/catch-flow-update/` contains tests, audit, engine captures,
earned playthrough, release checks and save report. The engine audio preview
plays seven bites, seven catches, then the snap; timestamps are in results.json.
Waveform/envelope/routing checks passed; perceived quality still needs listening.
Run `python tools/verify_catch_flow.py` to reproduce the focused previews.
