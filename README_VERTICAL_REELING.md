# FIH vertical reeling update

Current integrated game (`main.py`) keeps the vertical physics and Ready pause,
with anonymous dark, secret and boss tracking skins. There is no Game Over or
loss confirmation menu; cast again after the brief escape text. See
[current validation](docs/CATCH_FLOW_VALIDATION.md). The standalone pack notes
below describe the original prototype rather than the current game flow.


This replaces the original three-hit horizontal minigame with a compact vertical tracking panel, beside the player in normal fishing and to the right of the boss arena during reeling. No new dependencies beyond Pygame for previews; logic uses only Python's standard library.

- Press F to cast, Space on bite; hold Space to accelerate upward and release to fall. The progress starts at 30%, rises inside the bar, falls outside. At 100% the catch succeeds; at 0% it escapes. No health or death.
- Control = base 25% of the 124px track, multiplied by (1 + control_pct/100), capped at 65%. Resilience scales loss by (1 - resilience_pct/100), capped at 90% reduction. Existing KG, RNG, bait, luck, prices, and region IDs unchanged.
- Each fish now has movement pattern, speed and target-change interval. Difficulty also adjusts gain/loss. These are initial tuning values, not playtested.
- Boss attack mechanics remain unchanged; after an attack sequence the vertical reel starts at 45%. A successful reel reduces resistance by 25%, a failed reel damages the line and returns to attack if the line remains intact. Three broken-line attempts trigger Game Over. Final phase changes at 50% resistance and uses dart movement at higher difficulty.
- `vertical_reeling.py`: pure-Python Reeling, control_height, progress_loss, panel_position. `vertical_ui.py`: reusable Pygame VerticalPanel.draw. The caller must disable walking/shop interactions during reeling and integrate inventory, bait consumption, saved progress and catch rewards. The preview uses forced rarity and intentionally bypasses rod eligibility; the production game must use fishing_rules.roll_bite.

## Test
Install Pygame: `python -m pip install pygame`.
Run `python preview_fishing.py`: F cast, Space hook/hold/release, Tab cycle rods, 1/2 character, 3–7 forced test rarity, Left/Right face, R reset, Esc exit. Run `python preview_bosses.py`: 1–6 choose boss, WASD/arrows during attacks, hold/release Space during reeling, R retry, Esc exit. Run `python preview_ui.py` to view updated screens 11 and 18. Run `python test_vertical_reeling.py` for pure logic tests.

Extract the full updated library into a fresh folder or apply the patch to an unmodified original master library. Back up your project before replacing files. Existing artwork and assets outside this update are untouched. Previous standalone ZIPs are superseded for changed files; the asset library is not a fully integrated game. Pygame was unavailable in the creation environment, so live rendering, input feel and balance remain unverified.
