# Boss catches in inventory

The previous capture path recorded legendary wins only in discoveries and
permanent trophy flags. It never inserted an inventory catch. Every completed
boss encounter now updates a real protected inventory stack as well.

- The first capture adds its sprite, fixed catch kg and quantity 1. Repeated
  victories increment the same stack to x2/x3 while retaining favorites and
  held-item identity. A boss species uses one inventory slot; ordinary catches
  continue to use one slot each. Milestone gold and reward rods remain one-time.
- Backtick Inventory can select, favorite and hold a boss. Recent boss stacks
  appear in hotbar slots 4-7 with gold rarity strips and compact quantity badges.
- Bosses remain permanent, non-sellable trophies. Inventory and merchant details
  show Trophy; single-sale buttons are disabled, direct sale calls reject them,
  and Sell All protects them even without a favorite star. Quote snapshots also
  track quantity changes. Selling other catches preserves a held boss reference.
- Save validation permits one earned stack per boss with a positive integer
  quantity bounded by recorded discoveries. Unearned, duplicate or malformed
  stacks are rejected. Failed award transactions restore quantities/metadata.
- Older schema-1 documents without `boss_inventory_version` recover their
  existing boss trophies/counts in memory during load. The next normal save
  persists version 1; repeated loads do not duplicate stacks. The source file is
  never rewritten merely by loading. A full old bag retains all existing catches
  and may temporarily exceed capacity during recovery, using existing paging.

Recovery was checked using a read-only copy of the active source adventure:
Ancient Catfish x1, Coral Guardian x1 and Moonlight Jellyfish x2 appeared.
Actual-engine captures show those stacks, a favorited/held Jellyfish, protected
merchant details and Sell All keeping all trophies. One Sardine was added only
to that temporary QA copy to exercise selling; no live save was edited.

Six new regression tests cover awards, repeats/rollback, legacy recovery/full
bags, sale protection, holding/favorites/UI and invalid stacks. A fresh actual
boy/seed-700 journey reached Victory with the new trophy inventory behavior.
**297 tests passed** in the complete suite. The rebuilt executable's embedded
modules were checked for the new recovery/sale rules, then launched standalone
against a temporary copy of the legacy adventure. Loading kept its saved bytes
unchanged; all live-profile inspection remained read-only.
Evidence and screenshots: `artifacts/boss-inventory/`.

Restart the current game before testing the new behavior. Use `launch.cmd` and
Continue for the current source adventure. The rebuilt `dist/FIH.exe` has the
same fix but uses its separate AppData profile, as documented in WINDOWS_BUILD.md.
