# Animation polish

Executed 2026-11-29 with bundled Python 3.12 / Pygame 2.6.1.

## Implemented

- Existing boy/girl fishing frames now drive eased, cached rod rotations: a
  wind-up, forward release and settling pose. The bobber travels along a short
  arc, lands with the existing splash frames and leaves a fading ripple.
- Fishing line endpoints follow the actual rod tip and bobber. Waiting line
  has gentle slack; active reeling tightens it. Pull/release and tracking
  tension provide subtle visual feedback without affecting the reel rules.
- The Ready pause holds the initial reeling pose. Reeling cycles use the
  minigame's active clock, and pause freezes both. Catch lifting, empty-line
  retrieval and escape recovery transition back to the held rod smoothly.
- Equipped rods sway subtly when standing/walking and settle when selected.
  Held catches follow the same restrained motion. Walking animation follows
  actual distance moved, including partial movement at a collision boundary.
- Active fishing rods render with the player before foreground occluders.
  They no longer repaint over scenery that should cover the player.
- Boss animation clips begin at frame zero when their visual pose changes.
  Water and NPC animation use the continuous world clock, matching the other
  scenery instead of restarting with a scene-local timer.

All source sprites, character proportions, native 480x270 resolution and
nearest-neighbor scaling remain. There are no new images or dependencies.
The UI layout, movement controls, vertical reeling physics, RNG, rod statistics,
fish/bait rules, economy, maps and save schema are unchanged. The original
3/8-second casting duration is now a named constant with the same value.

## Verification

- **273 tests passed**, including eight animation regressions covering cached
  mirrored attachment geometry, cast flight/landing, Ready/pause, render purity,
  foreground occlusion, blocked movement, boss clip changes and world-clock
  continuity. Rendering neither consumes gameplay RNG nor rotates/loads assets.
- Actual-engine recordings cover both characters and opposite facings:
  walking with a rod, casting/landing, Ready/active reeling, real catch lifting,
  held-fish walking, empty-line retrieval and real escape recovery. A prepared
  boss fixture checks visual clip transitions without awarding a victory.
  **15 animated PNGs and 46 captured stills**, plus two contact sheets, are in
  `artifacts/animation-polish/engine/`. Contact sheets, reeling and catch frames
  were visually inspected at nearest-neighbor scale.
- Fresh-save automated journeys reached Victory with boy/seed 700 and
  girl/seed 1700, completed all five required island indexes and preserved
  progress on revisiting. These use actual game rules and temporary saves.
- Shake timing/cancel checks passed for five rod/bait combinations. Existing
  favorite, held-catch and confirmed-sale workflows and twelve real global
  optional-catch reels across six regions also passed.
- Asset audit decoded 1,131 images and 56 audio files with zero errors. The
  five existing merchant-anchor notices are intentional stall placements.
- Release checks resumed an earned 56-species save, verified the one-time
  reward, pause, left-facing fishing and UI states. Across 300 samples per
  scene, mean update/render time was 2.57-3.05 ms and p95 3.06-4.14 ms for five
  islands plus vertical reeling. These local dummy-driver measurements are
  below the 16.67 ms budget, not a hardware-wide FPS guarantee.
- The real `saves/progress.json` still loads and its SHA-256 matches the
  pre-update record. All writes during verification targeted temporary saves.

Rod rotations and mirrors are prepared once per rod and shared between actors
through AssetManager. Frame drawing uses cached surfaces and rounded pixel
coordinates. Cosmetic motion lives in `fih/motion.py` and has no random source.

Run `python tools/verify_animation_polish.py` to regenerate the engine clips.
Full evidence: `artifacts/animation-polish/`, including `tests.txt`, `assets.json`,
`engine/results.json`, both playthrough directories, `release/results.json`,
and `user-save-integrity.json`. Automated input establishes behavior; a human
play session remains the appropriate check for subjective animation feel.
