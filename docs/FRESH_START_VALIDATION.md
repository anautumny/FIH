# Fresh-adventure presentation

New adventures created through character selection now enter Balaring Harbor
with no hotbar slot selected and no visible held rod. The Wooden Rod remains
owned/equipped in the Bag; selecting slot 1 brings it into the player's hands.
Casting is rejected until that selection. Opening/closing the Bag without an
equipment change keeps the empty-handed state. Existing Continue, travel and
intentional equipment-change behavior are preserved.

The generic dock caption "Legendary requirements: B" was only a requirements
hint. It is removed and replaced with the normal "F: Cast" prompt. Eligible
boss atmosphere hints, actual rod/capacity/spot gates, fishing RNG and Index/
guide information are unchanged.

Three new tests cover both characters, bag round-trips and slot-1 toggling,
casting before/after selecting the rod, and the simpler dock caption with the
real boss gate still enforced. **300 tests passed** in the full suite; the
focused 29-test run also passed. The rebuilt executable's compiled modules
contain the fresh-start option and omit the old caption, and it launched from
a separate temporary folder. Native engine
captures show both empty-handed arrivals, both selected rods, and the updated
dock. All saves used for these checks are temporary.

Evidence: `artifacts/fresh-start/`. These are gameplay presentation changes;
they do not alter save schema, gear ownership, regional environments or reeling.
