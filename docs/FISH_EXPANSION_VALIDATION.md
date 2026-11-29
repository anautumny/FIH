# RAFFISHING fish expansion — executed validation

Historical initial-expansion record. The later fishing presentation/bait update
supersedes secret visibility and odds: discovered secrets now appear as optional
Index entries and have fixed 0.12% odds with Any preferences. See
[current validation](FISHING_FEEDBACK_VALIDATION.md).

Date: 2026-11-29. Runtime: bundled Python 3.12.10 / Pygame 2.6.1.
All automated adventures and UI fixtures used temporary saves. The real
`saves/progress.json` was only read to verify compatibility and integrity.

## Delivered behavior

- 25 distinct new regular species, distributed 3/4/5/6/7 across the five islands.
  Regular counts are now 8/9/10/11/12, and public indexes including bosses are
  9/10/11/12/13. The final boss brings the public total to 56.
- Five optional secret species bring the actual catalog to 61. These never
  enter the Index, island counts, collection pity or bait-shop hint lists.
  They are saved, sellable and use the original vertical reel. Boss branch
  probability is unchanged. Secrets have a separate very rare roll with a 4%
  branch cap, before ordinary fish selection and after boss selection.
- Sales use each fish's saved kg with a species minimum-weight base plus a kg
  premium. Anchovy examples: 0.10 kg → 18 G, 0.20 → 25 G, 0.30 → 32 G.
  Shop visits/reloads never reroll value; previews and actual proceeds match.
- Compact aligned Bag/Index rows, taller detail panels and separate action and
  footer areas. New-fish and secret popups center the cropped native fish icon
  and name as one row, with a six-pixel gap and a smaller 188×88 panel.
- Credits include RAFFISHING and all four requested full names. Original
  attribution remains. Secret catches use a sixth distinct existing audio cue.
- Existing earned completions/unlocks remain valid. They do not grant new fish.
  Fresh and unfinished regional boss gates require the expanded regular index.

## Automated checks

```powershell
.runtime/python.exe -m unittest discover -q
.runtime/python.exe tools/audit_project.py --decode --output artifacts/fish-expansion/assets.json
.runtime/python.exe tools/verify_fish_expansion.py
.runtime/python.exe tools/playthrough.py --final --character boy --seed 700 --output artifacts/fish-expansion/playthrough-boy
.runtime/python.exe tools/playthrough.py --final --character girl --seed 1700 --output artifacts/fish-expansion/playthrough-girl
.runtime/python.exe tools/verify_release.py --progress artifacts/fish-expansion/playthrough-boy/earned-progress.json --output artifacts/fish-expansion/release --samples 300
.runtime/python.exe tools/measure_economy.py --runs 100 --output artifacts/fish-expansion/economy.json
```

Results:

- **240 tests passed**. New coverage checks regional growth/uniqueness, monotonic
  pricing, sale/reload consistency, secret rarity/pity isolation, capacity,
  bait spending, secret saves, boss/index separation, fresh boss requirements,
  completed-save compatibility, compact UI bounds, credits and native sprites.
- After tightening popup spacing, the 21 catch-result, expansion and bag-capacity
  regression checks passed again. The full native UI capture tool passed again.
- Decode audit: **1,066 asset PNGs**, 55 preview PNGs and **38 audio files**,
  1,185 references, zero errors. Five existing merchant feet-anchor notes remain
  intentional because those NPCs sit behind their stall counters.
- Both fresh-save scripted adventures reached **Victory**, discovered all
  **56 indexed species**, bought rods through real shop transactions in order,
  hooked all bosses through fishing, exercised final-boss escape/re-hook, and
  revisited Balaring without losing progression. They did not grant gold,
  discoveries, rods or victories through fixtures.
- Five separate, explicitly forced **visual fixtures** landed every secret
  through the original vertical reel, saved each discovery and verified it
  stayed hidden from the Index afterward. Production secret odds were not raised.
- 36 native engine UI captures cover Bag rods/bait, every island's Index views,
  weight-based sale prices, credits, secret reels and compact secret popups.
  Sources: `artifacts/fish-expansion/ui/`. Sprite review:
  `artifacts/fish-expansion/sprite-review.png`.
- Actual UI previews were visually inspected for spacing, crisp edges and
  clipping, including the longest secret names. Screens are engine output,
  rather than UI mockups.
- Real user save SHA-256 is unchanged from before the expansion and loads under
  the new catalog. Evidence: `artifacts/fish-expansion/user-save-integrity.json`.

## Pacing and rendering

100 seeded financial samples, assuming successful reels, no bait, immediate
selling and ordered rod purchases, measured median catches per island of
**37 / 42 / 47 / 46 / 59**. Median total is **231**, compared with 210 under the
previous catalog/economy. The simulation excludes secret windfalls, failed reels,
boss casts and human skill; these counts are not a playtime estimate. Rod prices,
statistics, bait costs and boss rewards were retained. `balance_report.json`
records current results; its prior version is archived as
`artifacts/fish-expansion/balance-before.json`.

Headless native update/render tests at a 1440×810 window measured regional p95
between **3.62 and 4.18 ms**, and reel p95 **3.73 ms** (60 FPS budget 16.67 ms).
These are local scripted benchmarks and do not guarantee performance on other
hardware. Human difficulty, rare-catch frequency over long play and perceived
audio quality still benefit from normal playtesting.

## Asset provenance and preservation

All original 31 fish sprites remain in place. The 30 new raster designs were
generated with **OpenAI built-in image_gen, generate mode**, using a transparent
background. Python/Pygame cropped, nearest-neighbor reduced and quantized them
to the existing fish palette as **32×16 RGBA PNGs**, with hard alpha, at most nine
colors, consistent margins and distinct image signatures. No external art
service or new runtime dependency was added.

- Native assets: `assets/fish/level_01/` through `level_05/`.
- Source images and original catalog: `artwork/source/fish_expansion/`.
- Full prompt set: `artwork/source/fish_expansion/prompts.json`.
- Generation records: `artwork/source/fish_expansion/generated_sources.json`.
- Native asset/provenance manifest: `fish_expansion_manifest.json`.
- Repeatable integration: `tools/build_fish_expansion.py`.

The native 480×270 canvas, nearest-neighbor display, original character designs,
regional environments and approved vertical fishing layout are preserved.
