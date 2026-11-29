# Phase 1 executed validation

This historical report covers the original foundation delivery, which also
included early world/player and save features. Under the revised eight-phase
roadmap, world/player work belongs to Phase 2 and full save integration to Phase 5.
The executed checks below are unchanged; they do not establish completion of
those later phases.

Executed on 27 November 2026 (Asia/Manila), using the project-local Python 3.12.10
and Pygame 2.6.1 installation. This is application/logic/render verification;
fishing balance and a complete gameplay loop have not been manually playtested.

## Automated checks

- `python -m unittest discover -v`: 20 tests, including all six original reeling
  tests. Covers capture/escape, boss attempts/final phase, original capacity
  limits, state input/update isolation, root-relative cached resources, movement
  delta time/bounds/camera, menu and character flow, pause/save/continue, locked
  Sea Chart, resize/mouse mapping, new-game cancellation, corrupt saves,
  failed-save quit prevention, all-field persistence, invalid/forged unlocks,
  atomic-write failure, audio fallback/idempotence and asset reference integrity.
- `python tools/audit_project.py --decode --output docs/audit_results.json`:
  762 images and 38 audio files decoded, zero reference/decode errors.
  Five NPC height notices are documented map conventions, not missing assets.
- `python tools/smoke_test.py`: exercised 12 dynamic screens with an isolated
  temporary save, verified save roundtrip and executed 60 clock-driven frames
  using SDL's dummy driver.
- `python tools/smoke_test.py --visible --output artifacts/phase1-native`:
  exercised the same flow using SDL's **windows** display driver at **1440×810**,
  a **480×270** internal surface and an initialized audio mixer.
- `python main.py --frames 120 --screenshot artifacts/phase1/native-window-menu.png`:
  actual native-window entry point executed and exited successfully.

## Visual review

Viewed the contact sheets in `artifacts/phase1/contact-1.png` and `contact-2.png`.
Reviewed main menu, both character selections, Harbor village and pier, pause,
locked chart, guide dialogue, controls, Continue, new-game confirmation and
credits. No overlapping or clipped text was observed in these captured states.
The UI uses original nine-slice components and actual map art, not preview PNGs.

Audio assets decoded, tracks/effects initialized and music restart/cache behavior
was tested. Audible sound quality and loop seams were not assessed by listening.
The 60 FPS target is clock-limited in code; no hardware performance guarantee or
full-game performance benchmark is implied by this foundation smoke check.

## Scope

Only Balaring's exploration foundation is available. Time is loaded/persisted but
does not yet advance. Fishing, inventory/index screens, commerce, bait management,
boss UI/rewards, regional completion and later playable regions remain scheduled
in `ROADMAP.md`. Existing pure fishing/boss helpers are tested, not yet connected
to the integrated game. No original art or database balance values were changed.
