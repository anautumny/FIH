# Consistent rarity colors and sound identity

Implemented 2026-11-29 using the existing Python/Pygame game and source artwork.

## Presentation

| Rarity | Accent | Sound character |
| --- | --- | --- |
| Common | White | Short wooden pluck |
| Uncommon | Green | Soft bubble tone |
| Rare | Blue | Glass bell |
| Epic | Purple | Rounded hollow chiptone |
| Legendary | Gold/yellow | Low resonant chord and rising flourish |
| Secret | Pink | Shimmering sequence |
| Trash | Gray | Low rubber twang |

One shared palette colors catch-summary names/rarity, compact new-discovery
names/rarity, inventory names/rarity, hotbar and inventory slot indicators,
known Index rows, fish-merchant names and bite exclamations. A crisp dark
outline makes bright text readable on light panels. Favorite stars, slot
numbers, sprite size and selection borders remain separate from rarity strips.
Source fish artwork is unchanged. Unknown Index rows still reveal only clues.

The original alert shapes, outlines and white glints are reused in cached color
variants. Trash has its own gray alert; Secret retains its unique animated
exclamation with a pink accent. Legendary uses gold/yellow. The neutral reel
fish and separate secret/boss skins remain, without revealing hooked species.

Seven different instrument voices augment the separate bite and landing
rhythms, giving fourteen rarity cues distinct timbre as well as pitch/contour.
They are synthesized offline with standard-library math and cached at startup.
Attack/release envelopes and normalized peaks stay soft. Bites now use the
reserved feedback channel and temporary music ducking, so ordinary sound
traffic cannot hide them. Existing shake melodies, line snap and music remain.

No fishing rules, drop probabilities, capacities, rewards, progression, controls,
save schema or native 480x270 resolution changed in this presentation pass.

## Checks and previews

**287 tests passed** in the full regression suite. Existing progress still loads;
its SHA-256 and modification timestamp match the read-only start-of-task record.

Five new tests cover palette/alert consistency, binary alpha/caching, catch
text colors, inventory/hotbar strips and favorite stars, hidden Index metadata,
instrument mappings and protected bite playback under saturated effect channels.
Focused existing catch/result, inventory, soft-audio and optional-catch tests
also passed. The asset audit decoded 1,131 images and 71 audio files with no
errors (only the five intentional merchant-anchor notices).

`tools/verify_rarity_feedback.py` produced 28 actual-engine screenshots, one
cycling alert animation and an all-rarity color strip. It uses labeled visual
fixtures and a temporary save. Inventory, Rare discovery, Legendary summary and
all alert colors were visually inspected for contrast and alignment.

`artifacts/rarity-feedback/engine/rarity-voices.wav` presents seven bites, seven
landings, then the snap, separated by silence. Cue timestamps are in
`engine/results.json`. Tests establish waveform/envelope/routing behavior;
subjective sound quality still requires listening. Restart the game to load
the new cached cues if an earlier game instance is open.

Evidence: `artifacts/rarity-feedback/` contains test/audit reports, actual-engine
captures, audio preview and a read-only save fingerprint check.
