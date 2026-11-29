# Phase 2 — World and Player

Completed the remaining World and Player acceptance work under the revised
eight-phase roadmap. Inspected current application code, manifests, the V3
Harbor layout, existing character/NPC art, and V4/vertical-reeling specifications
before changing code. The existing 20-test suite passed before implementation.

## Implemented changes

| File | Change |
| --- | --- |
| `fih/player.py` | Extracted the existing actor into a reusable module, retaining speed/mechanics. Manifest-driven anchors, cached left/right frames, inspectable pose/frame, explicit stop and screen-space rectangle. |
| `fih/world.py` | Retained the V3 environment and painter order; NPC blink timing now reads the character manifest. Retains the old Player import for compatibility. |
| `fih/state.py` | Added a suspend lifecycle hook so overlays can stop the underlying actor consistently. |
| `fih/screens/harbor.py` | Connected portrait dialogue, stopped walking on suspension/resume, synchronized clamped loaded positions, enlarged hint text and used the existing V4 button for the inventory shortcut. |
| `fih/screens/dialogue.py` | Existing NPC portraits, wrapped text, bounded line/page/wheel scrolling and an overflow-only scroll indicator. Back/Enter/Escape remain available. |
| `fih/ui.py` | Shared wrapping and cached scrollable text; clips to the content area and restores the caller's clip. |
| `tests/test_world_player.py` | Eight regression tests for both actors, frame timing, mirroring, anchors, controls, overlays, NPCs, scrolling, draw order, saved position and caches. |
| `tools/verify_world.py` | Reproducible application verification with isolated temporary saves, scripted held keys and native-window captures. |

Original assets, region maps, character dimensions, rod/fish/bait statistics,
progression rules and the vertical fishing helpers were not modified. No
placeholder art was added. The main menu, save format and existing working
features remain supported.

## Executed verification

Using project-local Python 3.12.10 and Pygame 2.6.1:

```powershell
.\.runtime\python.exe -m unittest discover -v
.\.runtime\python.exe tools/audit_project.py --decode --output artifacts/phase2/audit-results.json
.\.runtime\python.exe tools/verify_world.py --visible --output artifacts/phase2-native
```

- All **28 tests** passed, including all original reeling/boss tests and all
  foundation tests. Player movement was checked at 30, 60 and 120 simulated FPS.
- All **762 images** and **38 audio files** decoded. No missing references or
  dimension errors. Five fish-merchant height notices remain documented,
  intentional stall anchoring conventions.
- The actual Pygame application ran on SDL's **windows** driver at **1440×810**
  with a **480×270** canvas for both boy and girl.
- Scripted movement covered all four walk frames in both directions, both map
  boundaries/camera limits, idle/blink, all three NPC interactions, frozen world
  updates under dialogue/pause, and character/position save-continue.
- Each character also completed **30 clock-driven walking frames** in the actual
  application loop. All checks used temporary saves, leaving player saves alone.
- Saved **19 captures per character**, plus world/dialogue contact sheets and
  `world-results.json` in `artifacts/phase2-native/`.

## Visual review and limits

Viewed both characters' world and dialogue contact sheets. Reviewed selection,
representative left/right walk frames, both boundaries, NPC portraits/dialogue,
blink, pause, Continue and clock-driven walking. No overlapping or clipped
foreground-interface text was observed. Larger hint text fits its band; the
inventory shortcut has an opaque V4 button background. NPC content and controls
have separate rectangles. The fish stall counter correctly draws over actors.

Normal NPC messages currently fit without scrolling. An automated long-message
fixture verified line/page/wheel scrolling to the final word, clipping, clip
restoration and unchanged world state; it does not add fictional production
dialogue. Existing image/font/mirroring caches were checked during animation.

Input was scripted rather than entered by a human. Native rendering and frame
execution do not imply a full-game performance guarantee or manual playtesting.
Fishing, economy, index/boss progression and day/night integration are still
scheduled in Phases 3–7. Phase 3 is next; the approved vertical mechanic remains
unchanged and ready for integration.
