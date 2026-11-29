# FIH / 04 — Balaring Harbor

Level 1 is renamed from Cinnamon Harbor to Balaring Harbor. Keep the cinnamon coastal palette. This is a fictional stylized level, not a geographic reconstruction.

Extract into the same project root as Packs 01 and 02. Pack 03 can coexist, but its fishing test is separate. Run `python preview_balaring.py` after installing pygame (`python -m pip install pygame`). A/D or arrows: walk; Tab: character; E: test NPC interaction; F: inspect fishing zone; 1–4: change sky; Esc: quit.

The level JSON contains a 960×272 world, 480×270 viewport, 16px tiles, walk bounds, spawn, NPC positions, layer order and regular/legendary fishing-zone definitions. Fishing, shops, bestiary and boss logic are not integrated yet; E/F display test messages. All 12 new sprites have transparent PNG backgrounds. Shared tiles, vegetation, docks, sky and NPCs are referenced from earlier packs, not duplicated. The legendary zone records the required complete regular bestiary and Harbor Master Rod; the final game must enforce these requirements.

Rename any old game-code references from `Cinnamon Harbor` to `Balaring Harbor` and `cinnamon_harbor` to `balaring_harbor`. Earlier ZIPs are unchanged; inspected scripts and JSON contained no old-name references.

PNG dimensions, transparency, map references, syntax and archive integrity checked. Live Pygame execution not tested because pygame is unavailable in the creation environment. See CREDITS_balaring.txt.
