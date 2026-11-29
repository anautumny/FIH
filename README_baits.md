# FIH — Bait collection

The integrated game has **14 baits**. The original eight remain unchanged; six
new native 16×16 sprites and regional shop items are added:

| Bait | First shop level | Price | Lure bonus | Luck bonus |
| --- | ---: | ---: | ---: | ---: |
| Rice Grains | 1 | 6 G | 2% | 0% |
| Crab Meat | 2 | 30 G | 5% | 10% |
| Seaweed | 2 | 18 G | 3% | 2% |
| Sand Flea | 3 | 42 G | 8% | 10% |
| Caddis Larva | 4 | 65 G | 10% | 12% |
| Deep Chum | 5 | 110 G | 5% | 22% |

Matching regular fish receive the same ×3 bite-weight boost as other preferred
baits. New regular species use appropriate local preferences; no preferred bait
requires a higher shop level than its fish's island. Unavailable shop stock stays
hidden. Existing bait ownership/equipment persists when revisiting earlier shops.

Secret fish prefer **Any** bait, season, time and weather. They always have a
fixed **0.12% chance per eligible bite**; bait and rod luck cannot increase it.
Consumed bait still follows the normal one-per-bite rule, including secret bites.
Cancellation before a bite preserves bait. See `README_fish.md` and
`docs/FISHING_FEEDBACK_VALIDATION.md` for current rules and validation.

New sources/prompts: `artwork/source/bait_expansion/`. Native assets:
`assets/baits/`, listed in `bait_expansion_manifest.json`. Built-in image_gen
generation was followed by Python/Pygame nearest-neighbor size/palette fitting;
see `CREDITS_fishing_feedback.txt`.

## Historical Pack 07 notes
8 transparent 16 x 16 PNGs. Extract alongside previous packs. `data/baits.json` defines bait IDs, prices, shop availability, lure speed, universal luck, and preferred luck. All preferred baits triple the fish's selection weight (not its final probability). Bait is optional; consume one on bite, even if reeling fails. No bait needed for legendary encounters. No bait can bypass time, spot, or KG restrictions. If bait runs out, continue with no bait. Bait does not modify control or resilience. The existing rod merchant can sell bait; a separate NPC is unnecessary. Prices are initial balancing values. Preserve credits.
