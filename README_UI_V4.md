# FIH UI V4

Approved compact design: 40 x 108 native-pixel reeling panel, one moving fish lane and one slim capture progress meter, with percentage above it. The logical 124 px track and balancing remain unchanged. Seven visible inventory slots; press I to open inventory, I or Esc to close. No logo, bait slots, health, stamina or hit counters in gameplay HUD. Bait data and shop remain separate for integration.

Run `python preview_fishing.py` (F cast, Space hook/hold/release, I inventory when idle, Tab rod, 1/2 character, 3-7 test rarity, arrows facing, R reset, Esc exit). The inventory uses sample items, not persistent game state. `python preview_ui.py` displays the revised gameplay, inventory and boss reeling previews plus the existing menu/shop screens. `python preview_bosses.py` uses the compact meter during reeling. The full game is not integrated. Other menu/shop previews are retained; not all screens were redesigned.

Pygame is not installed in the authoring environment. Logic tests, PNG dimensions, syntax and archive integrity are checked; live rendering, all dynamic text combinations and gameplay integration remain untested.
