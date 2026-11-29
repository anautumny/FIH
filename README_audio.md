# FIH — Pack 11: Audio

The original pack contains 38 procedurally synthesized tracks/effects, retained
unchanged. The integrated library now contains **56 audio files**, adding sixteen
soft timing notes and two secret chimes. No external music or recorded samples
were used. OGG music and ambience loop except the victory fanfare; WAV effects
are one-shots. Tiny loop-boundary compression artifacts may be audible.

## Preview

Install pygame if necessary (`python -m pip install pygame`), then run `python preview_audio.py`. Left/right changes category, up/down chooses an item, Enter or Space plays, S stops, +/- adjusts volume, Escape exits. Music and ambience can play together with effects. Existing previews are not replaced.

## Integration

```python
from audio_manager import AudioManager
# After pygame.init()
audio = AudioManager()
audio.play_music('balaring_harbor')
audio.play_ambience('ocean_waves')
audio.play_sfx('cast')
audio.bite('epic')
```

Use music IDs main_menu, balaring_harbor, banago_coast, sipalay_shores, patag_highlands, mambulac_depths, night, boss_battle, final_boss, victory. Stop ambience before boss encounters if desired. `reel` is a short click, not a continuous loop; use on reeling start or discrete events, not every frame while Space is held. `bite_normal` is the common alert. The audio manifest lists all paths and suggested volume values. No numpy/scipy/soundfile dependency is required for playback.

Validation: files decoded and inspected numerically; Python scripts compiled. Actual listening, perceived audio quality, loop audibility, and Pygame playback are not verified in this environment.

## Integrated catch feedback

`AudioManager.catch(rarity)` plays a dedicated landing melody for Common,
Uncommon, Rare, Epic, Legendary, Secret and Trash catches. A reserved effects channel
protects the catch sound and briefly ducks music. Seven separate `hook_*` cues
signal bites; seven `land_*` melodies distinguish catches through rhythm,
register, note count and contour. Secrets have a separate twinkling sequence,
bosses a low chord and rising flourish, and Trash a low descending motif. The integrated game has
quieter music/waves and persistent Master, Music, Ambience and Effects controls.
`AudioManager.escape()` plays a soft fibre/string snap on the reserved feedback
channel, including when normal effect channels are full. Automated mixer checks
verify fifteen different bite/landing/snap cues and safe silent fallback;
perceived loudness and audio quality still require listening.

Fishing effects are filtered to reduce harsh high frequencies, peak-limited and
given gentle attack/release envelopes in cached copies; source files remain
unchanged. Effects are decoded/prepared at startup to avoid timing-game hitches.
`AudioManager.shake(rating, letter)` chooses one of sixteen melodic cues: four
Q/W/E/R pitches, each with distinct Perfect, Good, Early and Late voicings.
Duplicate/held taps do not retrigger a beat. Mouse taps use the same path.
`tools/build_fishing_audio.py` reproduces 33 generated WAVs (sixteen shake notes,
two retained secret cues, fourteen rarity cues and a snap) using only the
Python standard library. See `CREDITS_fishing_feedback.txt` for provenance.

The rarity identity pass also gives each rarity its own timbre: Common wooden
pluck, Uncommon bubble tone, Rare glass bell, Epic rounded chiptone, Legendary
low resonant chord, Secret shimmer and Trash rubber twang. Both hook and landing
motifs use these voices with soft envelopes. Bite alerts use the protected
feedback channel and briefly duck music, just like catches. Busy ordinary
effects cannot drop the bite cue. `voice` metadata in the audio manifest records
each generated instrument. Listen to the separated cue preview in
`artifacts/rarity-feedback/engine/rarity-voices.wav`.
