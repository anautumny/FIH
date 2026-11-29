# FIH — UI asset pack 09

Extract into the same FIH project directory. This pack also runs standalone. The 47 component PNGs are native-resolution transparent sprites: use nine-slice panels, buttons, slots and bars for adjustable dimensions. The 17 screen PNGs in `previews/ui/` are **reference snapshots**, not playable screens; they show sample data and use existing art from packs 01–08. The dynamic navigation demo is separate. Do not use the screenshots as the production UI: render the components over the actual live game state.

## Preview
Install Pygame (`pip install pygame`), then run `python preview_ui.py`.
- Arrow keys / Page Up / Page Down: browse screenshots.
- Home / End: first / last screenshot.
- Tab: switch between gallery and interactive navigation demo.
- In navigation demo: arrow keys and Enter select menus/regions. The example has two regions unlocked and rejects locked regions. Esc returns; Esc in gallery exits.

## Integration
`ui_components.py` provides native pixel nine-slice panels/buttons/slots and progress bars. `ui_navigation.py` provides selection and locked-region checks. Draw the UI on a 480 x 270 logical surface, then scale by an integer factor using `pygame.transform.scale`. Use Pygame's bundled default font or a separately licensed font. The screenshots use a small rasterized preview font; no font files are included.

UI states: main menu, character select, sea chart, normal HUD, inventory, bestiary, rod shop, bait shop, selling, dialogue, regular fishing, boss HUD, pause, fish escaped, game over, region complete and victory. The HUD contains no player health or energy. Boss resistance and line durability are separate. Three boss attempts are shown per existing project design; obtain instructor approval for the lives substitution. All game state, economy, save/load, fishing and battle logic must still be wired into the final game. No boats.

Sample previews deliberately show different states of progression, not a single coherent save file. Existing assets retain their original credits.
