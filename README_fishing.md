# FIH / 03 — Fishing animations and effects

Current integrated game: eased cached rod poses, bobber flight/splash, reeling
tension and smooth held-item/catch/retrieval motion reuse these source frames.
See [animation validation](docs/ANIMATION_POLISH_VALIDATION.md) for actual-engine
clips and current tests. The standalone pack notes below describe the original
asset preview; launch `main.py` for the complete game and current mechanics.

44 individual RGBA PNGs. Uses the original Pack 02 boy/girl sprites as the base. Extract into the same FIH project root as Packs 01 and 02; this update replaces existing files. The demo uses the master library, including fish and rods.

## Preview

```sh
python -m pip install pygame
python preview_fishing.py
```

F casts; wait 2–5 seconds for the bite; Space hooks within 3 seconds, then hold Space to rise and release it to fall. Keep the fish inside the green bar: progress reaches 100% to catch it or 0% to lose it. 1/2 select the character, 3–7 select a forced test rarity (including legendary for testing only), Tab cycles rods, Left/Right sets facing while ready, R resets, Esc quits. The demo is only an animation/reeling test: it does not award fish, gold, or bestiary progress. No audio yet. No player health system.

## Sprite conventions

Character fishing frames are 48x48, right-facing, with a bottom-center canvas anchor (24,48). Draw at (foot_x-24, foot_y-48). The character body is the same size as the previous 32x32 walking sprite. The extra space accommodates arm movement. Use nearest-neighbor scaling and keep the foot position fixed. A one-pixel celebratory hop is intentional.

Both characters have 3 casting frames (8 fps, once), 2 waiting (2 fps, loop), 3 reeling (8 fps, loop), 2 catch_success (5 fps, once), and 2 catch_failed (5 fps, once). End poses can be held. Rods are NOT baked into the PNGs. `fishing_manifest.json` contains frame-specific hand coordinates and suggested rod-tip coordinates/angles for rendering a detached rod. Tip coordinates may extend beyond the character canvas. The demo draws a temporary wooden rod with Pygame lines; the complete equipment art is in Pack 06. For left-facing sprites, flip the character and reflect local x coordinates with 47-x, including rod tip. Draw the fishing line separately from tip to bobber.

Bobber sprites: 16x16, idle 2 frames, splash 3, bite 2. Water splash: 24x16, 3 frames. Alerts: 12x16, one per rarity. Modular vertical minigame assets: frame 54x156, background 32x124, target zone 30x32 (height scales dynamically), indicator 22x11, progress bar 10x124. Draw the actual progress fill dynamically. The rarity colors follow the agreed white, green, blue, purple, gold sequence. Preview art is not intended as a complete game screen.

Validation: PNG dimensions, binary transparency, manifest paths, counts, Python syntax and ZIP integrity checked. Pygame was not available in the creation environment, so live behavior remains to be tested locally.
