# Fishing presentation, soft audio and bait update

Executed 2026-11-29 with bundled Python 3.12.10 / Pygame 2.6.1. All captures and
adventures used temporary saves. The real save was read for compatibility/hash
checks and remains unchanged.

## Result

- A cleaner reel retains the original 40×108 footprint (54×108 with the vertical
  progress penalty), native palette, Ready pause, 124-unit logical track, rod
  statistics, fish movement, catch gain/loss and controls. A clear track and
  slim progress gutter improve separation. Physics and fishing difficulty were
  not modified.
- All tracking targets use the existing neutral indicator, including already
  discovered species and boss reels. The actual fish sprite cannot leak through
  the renderer's legacy `fish_image` argument. Actual catch art appears after
  landing. Secret markers have cached violet shimmer/sparkle frames and their
  own animated violet/gold exclamation.
- Shake rings remain circular with existing randomized timing and lure-based
  work. Feedback settles after an attempt. Sixteen soft melodic cues distinguish
  Q/W/E/R pitches and Perfect/Good/Early/Late timing. Mouse and keyboard use the
  same path; repeated taps do not replay an attempted beat.
- Casting, splash, reel, reel results, bite cues, line break, catches and unlock
  feedback use softened cached audio copies with a gentle low-pass filter, peak
  limit and attack/release envelope. The source files remain intact. Secret bite
  and catch have separate original chimes. Decoding and filtering happen at
  startup to prevent a hitch during timing or catch feedback. Existing sound
  controls, mute/fallback, reserved catch channel and music ducking remain.
- Secrets have no Index slot until discovered. Caught secrets become optional
  entries, with **Any** displayed for bait, season, time and weather. Their chance
  is exactly **0.12% per eligible bite**. Rod luck, bait, environment and collection
  pity cannot boost it. Disjoint special-bite intervals keep this absolute chance
  fixed even when a boss is available; existing boss chance is preserved. The
  required 56-species collection and island completion totals exclude secrets.
- Six new baits bring stock to 14: Rice Grains, Crab Meat, Seaweed, Sand Flea,
  Caddis Larva and Deep Chum. Shop stock grows by level as 6/9/11/13/14; future
  items remain hidden. Appropriate new regular species prefer the new baits.
  No preferred bait unlocks later than the fish's island. Old eight bait prices,
  statistics, ownership and equipment are preserved.

## Verification

- **250 tests passed**, including new checks for no fish-sprite spoilers,
  animated crisp secret feedback, discovered-only optional Index entries,
  single-attempt shake audio, distinct/enveloped timing sounds, preloaded audio,
  all new bait stock/assets/transactions, and fixed secret odds across rods,
  baits and environmental conditions. Actual bite selection was also tested
  with and without a ready boss. Report: `artifacts/fishing-feedback/tests.txt`.
  After making the secret's fixed chance visible in its Index header, all 25
  affected bait/presentation/collection/Index checks and 56 UI captures passed again.
- Asset audit decoded **1,072 asset PNGs**, 55 preview PNGs and **56 audio files**;
  all 1,209 references passed, with zero errors. Five intentional stall-merchant
  feet-anchor notes remain. Report: `artifacts/fishing-feedback/assets.json`.
- A fresh scripted adventure reached Victory with all 56 required discoveries,
  actual ordered purchases, fishing-hooked bosses, final-boss escape/re-hook and
  a return to Balaring. No gold, discoveries or victories were injected.
  Evidence: `artifacts/fishing-feedback/playthrough/`.
- Five separate explicit secret fixtures landed through the actual vertical
  reel, then verified a saved optional Index entry. Production odds were not
  raised. **56 native engine captures** cover reels, Ready, secret exclamations,
  secret popups/Index entries, Bag, regular Index and credits. Evidence:
  `artifacts/fishing-feedback/engine/`.
- Native shake verification passed mouse/keyboard timing, random beats,
  rod-lure comparisons, pause/help, empty-line cancellation and disabled
  retrieval after a bite. Evidence: `artifacts/fishing-feedback/shake/`.
- All five shop UI checks passed available-stock boundaries, buy/equip/save,
  insufficient-gold messages and preserved late bait on an early-island revisit.
  Captures: `artifacts/fishing-feedback/bait-shops/`.
- Resume/reward, letterboxing and update/render benchmarks passed in
  `artifacts/fishing-feedback/release/`. Reel p95 was 3.23 ms; the largest regional
  p95 was 3.38 ms. The reel remained within the 16.67 ms
  60 FPS frame budget in local headless tests. This is a scripted local benchmark,
  not a guarantee for other hardware.
- Original save hash is unchanged and it loads successfully. Evidence:
  `artifacts/fishing-feedback/user-save-integrity.json`.

Screens were inspected for alignment, clipping, crisp pixels and separation of
the tracking target from actual catch art. Automated audio checks verify peaks,
zero-valued starts/ends, distinct waveforms and cache-only playback. A short
listening sample is `artifacts/fishing-feedback/soft-audio-preview.wav`; measured
values are in `audio-metrics.json`. Perceived loudness and human difficulty still
benefit from normal playtesting.

## Sources and rebuilds

Six bait designs were generated with **OpenAI built-in image_gen, generate mode**,
with transparent backgrounds, then fitted to native **16×16 RGBA** using Python/
Pygame nearest-neighbor reduction and the original bait palette. Generated
sources are copied into the project; no production image relies on an external
path. Original fish/character/bait sprites and regional environments remain.

- Native bait assets: `assets/baits/`, listed in `bait_expansion_manifest.json`.
- Source images, full prompts and original bait data:
  `artwork/source/bait_expansion/`.
- Bait rebuild: `tools/build_bait_expansion.py`.
- Updated fish assignments/fixed secrets: `tools/build_fish_expansion.py`.
- Soft audio synthesis: `tools/build_fishing_audio.py` (Python standard library).
- Attribution: `CREDITS_fishing_feedback.txt`, `CREDITS_MASTER.txt`.

No runtime dependency beyond Python/Pygame was introduced.
