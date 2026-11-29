# Favorite catches, confirmed bulk sales and visible held fish

Executed 2026-11-29 with bundled Python 3.12.10 / Pygame 2.6.1.

## Behavior

- **Sell All** (button or S) opens a review showing the number of eligible
  catches, favorites kept, exact kg-based gold proceeds and resulting balance.
  Cancel is selected initially. Escape/Cancel leaves inventory, gold and the
  save untouched. No sale happens until Sell all is explicitly confirmed.
- The confirmation snapshots the inventory and rechecks it before committing.
  If catches/weights/favorites changed, it requests a fresh review. Queued Enter
  events and duplicate callbacks cannot sell twice. Save failure rolls back
  gold, catches and metadata, preserving the prior save.
- **F**, the inventory star button, or **right-clicking a catch** toggles its
  favorite status. It saves immediately. Gold stars appear on inventory cells,
  recent hotbar catches and fish-merchant rows. Favorites belong to individual
  catches, so two fish with identical species/kg can be treated differently.
- Sell All skips favorites and explains an all-favorite bag. Explicitly selling
  one selected favorite with Sell fish is still available, matching bulk-only
  protection. Selling never removes discoveries. Favorite catches still occupy
  normal storage space; the 30-catch limit remains.
- **Enter / Hold** in the inventory selects the catch and returns to the shore.
  Selecting it again stows it. **4–7** also hold/stow recent catches; **1** returns
  to the equipped rod. Any stored catch can be held, including older catches
  outside the four recent hotbar slots and optional secret/trash catches.
- The actual item sprite appears at the character's existing hand position,
  mirrors with facing and follows the normal walking bob. Both character
  designs, walking frames and source assets are reused. Held items draw inside
  the player layer, so existing foreground occlusion remains valid.
- Holding a catch stows the visible rod and cannot cast. Selling other catches
  remaps the held catch correctly; a held favorite survives Sell All. Selling
  the actual held catch clears its visual rather than holding a different fish.
- Favorite flags are optional boolean metadata on existing schema-1 catch
  dictionaries. Older saves have no flags and remain valid without rewriting.
  Transaction rollback restores dictionaries/list membership in place so held
  catch references and duplicate fish stay consistent even after save errors.

## Verification

- **265 tests passed**. Ten new tests cover individual favorite identity,
  persistence/invalid flags, quote accuracy, protected bulk sales, cancellation,
  paused time, stale quotes, all-favorite bags, duplicate/queued confirmation,
  rollback and original save preservation, keyboard/mouse controls, old catch
  holding, held-item remapping and cached mirrored rendering for both characters.
  Existing purchase, rod equip, progression and fishing checks remain passing.
  Full report: `artifacts/favorites-sales/tests.txt`.
- After final inventory hint/right-click cleanup, all **29 affected favorite,
  Bag/HUD and equipment checks passed** again.
- Actual-engine workflow used a temporary save with 10 catches. Two catches
  were favorited with mouse/keyboard. Both characters carried the selected
  Cennejay Ray, standing/walking and facing both directions. Casting stayed
  blocked until the rod was selected. Cancel left the adventure unchanged.
- The review showed **8 catches sold, 2 favorites kept, 182 G earned**, taking
  gold from **250 to 432**. Confirmation saved exactly those results. The held
  favorite remained visible after the sale, and both protected catches and all
  discoveries survived reload. Eleven native UI/gameplay captures and report:
  `artifacts/favorites-sales/`.
- A fresh seeded new-save adventure reached Victory with all 56 required fish,
  ordered rod purchases, confirmed merchant sales, fishing-hooked bosses,
  final-boss escape/re-hook and a return to Balaring. Evidence:
  `artifacts/favorites-sales/playthrough/`.
- Asset audit decoded **1,076 asset PNGs**, 55 preview PNGs and **56 audio files**;
  all **1,213 references** passed with zero errors. Existing five stall-merchant
  anchor notes remain intentional. Report: `artifacts/favorites-sales/assets.json`.
- Resumed-save/reward/scaling checks passed. Local headless regional p95 frame
  time stayed at or below **3.65 ms** and reel p95 was **3.40 ms**, within the
  16.67 ms 60 FPS budget. Report: `artifacts/favorites-sales/release/`.
- Real user save SHA-256 is unchanged and the legacy save still loads. It was
  only read for verification. Evidence:
  `artifacts/favorites-sales/user-save-integrity.json`.

Screens were visually inspected for alignment, readable numbers, star placement,
carried-fish attachment and separation of footer details from Hold/Stow controls.
Automated pilots/benchmarks are not a substitute for human playtesting.

## Implementation and assets

`fih/economy.py` owns quotes, favorite toggles and atomic sales.
`fih/screens/sale_confirmation.py` owns the review state.
`fih/screens/fish_inventory.py` owns star/hold controls.
`fih/screens/harbor.py` maintains the selected catch; `fih/player.py` caches and
draws carried sprites. Native stars are cached code-drawn UI components in
`fih/ui.py`. All fish, character, environment and audio source assets are reused.
No new artwork files, generation calls or runtime dependencies were needed.

Reproduce the focused engine check with:

```powershell
.runtime/python.exe tools/verify_favorite_sales.py
.runtime/python.exe -m unittest tests.test_favorite_sales_holding -v
```
