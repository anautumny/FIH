# FIH / 02 — Characters & NPCs

23 original programmatically drawn native-resolution RGBA PNGs. Designed to match the 01 Shared Environment pack's simple side-view cinnamon coastal palette. These are starter game sprites, not a full game.

## Install and preview

Extract into your FIH project root, merging `assets/` with the previous pack. Unique documentation/preview filenames avoid overwriting pack 01. Run:

```
python -m pip install pygame
python preview_characters.py
```

A/D or arrows: walk. 1/2: boy/girl. Esc: quit. Preview is standalone; the environment shown in the static example comes from pack 01. The live test uses a simple ground plane to isolate movement. No collisions or NPC interaction are implemented.

## Sprite conventions

- All PNGs are 32x32 with binary transparency; no smoothing. All movement frames face right. Use `pygame.transform.flip(frame, True, False)` to face left.
- Movement frames are bottom-center anchored at (16,32) relative to the canvas top-left; draw at `(foot_x - 16, foot_y - 32)`. The anchor is the canvas boundary, not an opaque pixel coordinate.
- `assets/characters/boy/` and `girl/`: `idle/00.png`, `idle/01.png` (blink), `walk/00.png` to `walk/03.png`, `portrait.png`.
- `assets/npcs/rod_merchant/`, `fish_merchant/`, `harbor_guide/`: `idle/00.png`, `idle/01.png`, `portrait.png`.
- Walk cycle: 8 fps. Idle: show frame 00 except the last 0.13 seconds of a 2-second cycle (frame 01). NPCs can stagger blink timing.
- Portraits are 32x32; use for character selection and dialogue. Fishing animations, rods, and effects are intentionally reserved for subsequent packs.
- `character_manifest.json` lists every source sprite, format, resolution, and animation timing.
- `previews/character_catalog.png` and `previews/characters_in_environment.png` are reference images, not in-game sprites.

Validation: PNG files, alpha values, dimensions, frame counts, and ZIP integrity checked. The Pygame preview is syntax-checked; live execution requires Pygame, unavailable in the creation environment.

See CREDITS_characters.txt. Confirm whether AI-assisted art is permitted for your course.
