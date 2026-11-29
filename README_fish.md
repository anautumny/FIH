# FIH — Fish collection

The integrated game has **63 catch types**: 50 regular indexed fish, five regional
bosses, the Abyssal Serpent, six optional secret fish and one rare Trash item. Every catch has an
individual transparent 32×16 PNG. The original 31 sprites are retained; the
32 additions use the same native size and original fish palette.

| Island | Regular fish | Boss | Public index total | New regular additions |
| --- | ---: | ---: | ---: | ---: |
| Balaring Harbor | 8 | 1 | 9 | 3 |
| Banago Coast | 9 | 1 | 10 | 4 |
| Sipalay Shores | 10 | 1 | 11 | 5 |
| Patag Highlands | 11 | 1 | 12 | 6 |
| Mambulac Depths | 12 | 1 | 13 | 7 |
| Abyss | 0 | 1 | 1 | 0 |

All new species are unique to their island. Fresh regional boss eligibility
requires all that island's regular fish, the existing required rod and the
legendary fishing spot. Secret fish have no Index rows or clues until caught.
Discovered secrets appear as optional entries and never add progression
requirements or completion count slots. Existing completed saves keep
their earned unlocks; new discoveries are never granted automatically.

`data/fish.json` defines the catalog, weight bounds, preferred bait/season/time/
weather, movement, progress penalty and sprite path. Preferences stack as bite
weight boosts: bait ×3, season ×2, time ×1.5 and weather ×1.5. Mismatches do not
block a catch. Uncaught indexed fish show only a short clue and silhouette.
Each fish's capacity bounds still apply. Bait is consumed once on bite.

## Weight-based sale values

`sale_value` in `fishing_rules.py` calculates:

```python
round(min_sell_gold + (weight_kg - weight_min_kg) * sell_gold_per_kg)
```

Here `min_sell_gold` is the species price at minimum weight, and
`sell_gold_per_kg` is the premium per extra kg. Weight is rolled once when the
fish bites. Reopening a shop, selling separately or reloading never rerolls the
value. For example, an Anchovy at 0.10 / 0.20 / 0.30 kg sells for 18 / 25 / 32 G.
Sales preserve discoveries; bosses remain unsellable trophies. Ordered rod
purchases, bait costs, boss rewards and rod statistics are unchanged.

## Optional secret catches

One regional secret fish inhabits each normal island. **Cennejay Ray** is an
additional global secret that can bite at any legal fishing spot on any island,
including the active Abyss shore. Each secret has a fixed
**0.12% chance per eligible bite**, cannot be forced by collection pity, and uses
the approved vertical reeling mechanic. Preferred bait, season, time and weather
all display **Any**. Bait, rod luck and environmental conditions cannot boost
secrets. Disjoint boss/secret roll intervals keep this absolute chance fixed
even while a boss is available, and preserve the existing boss bite chance.
First catches receive a
compact **Secret catch!** popup, are saved and can be sold normally. They never
appear as undiscovered Index slots or in bait-shop attraction hints. After a
catch they appear in the Index as optional secret entries.

**Brep ni Raffy** is a funny underwear item in the new **Trash** rarity. It can
bite across the same global waters at **0.50% per eligible bite**. It has Any
preferences, cannot be boosted, uses one catch slot, and sells for a small
weight-based amount. Its Index entry is hidden until caught and remains optional.
Adding global catches preserves the five regional secrets' fixed odds and boss
bite chances. Neither new catch is required for progression. Catch popups no
longer include an inventory count.

The tracking minigame always uses the existing neutral fish indicator, including
for known species. Actual fish artwork appears only after landing. Secret
targets shimmer violet and have a unique animated exclamation and soft chimes.
See `docs/FISHING_FEEDBACK_VALIDATION.md` for the current presentation/bait update.
See `docs/GLOBAL_CATCHES_AND_ICONS_VALIDATION.md` for the global catches and larger icons.

Secret art and names celebrate RAFFISHING. See `CREDITS_team.txt` and
`CREDITS_fish_expansion.txt`. Source images, full generation prompts and the
original catalog snapshot are archived in `artwork/source/fish_expansion/`;
`fish_expansion_manifest.json` lists the native assets. Integration is repeatable
with `tools/build_fish_expansion.py` and uses Python/Pygame only. Sources were
generated with OpenAI's built-in image_gen tool, then reduced with nearest
neighbor scaling and matched to the existing palette. Original credits remain.

See `docs/FISH_EXPANSION_VALIDATION.md` for executed checks, engine screenshots,
playthroughs and pacing measurements. `balance_report.json` is the current
financial pacing report; it does not estimate human playtime or difficulty.
