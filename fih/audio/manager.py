"""Runtime audio helper for FIH. Requires pygame, no additional runtime libraries."""
from pathlib import Path
from fih.core.config import ROOT
from array import array
import json
import logging
import math
import pygame

class AudioManager:
    DEFAULT_LEVELS = {'music': .45, 'ambience': .30, 'sfx': .80}
    AMBIENCE_TRIM = {'ocean_waves': .45, 'waterfall': .60}
    SOFT_EFFECTS = frozenset(('cast', 'splash', 'reel', 'reel_success', 'reel_miss', 'line_break', 'catch_success', 'unlock',
        'bite_normal', 'bite_uncommon', 'bite_rare', 'bite_epic', 'bite_legendary', 'captured'))
    CATCH_SOUNDS = {
        rarity: f'land_{rarity}' for rarity in ('common','uncommon','rare','epic','legendary','secret','trash')
    }
    BITE_SOUNDS = {rarity:f'hook_{rarity}' for rarity in CATCH_SOUNDS}

    def __init__(self, root=None, enabled=True, levels=None):
        self.root = Path(root) if root else ROOT
        self.tracks = {x['id']: x for x in json.loads((self.root/'data/manifests/audio_manifest.json').read_text(encoding='utf-8'))['tracks']}
        self.cache = {}
        self.current_music = None
        self.current_ambience = None
        self.master_volume = 1.0
        self.levels = dict(self.DEFAULT_LEVELS)
        if levels:
            for category, value in levels.items():
                if category in self.levels:
                    self.levels[category] = max(0.0, min(1.0, float(value)))
        self.enabled = enabled
        self.ambient_channel = None
        self.catch_channel = None
        self.catch_ducking = False
        if enabled:
            try:
                if not pygame.mixer.get_init():
                    pygame.mixer.init(frequency=44100, size=-16, channels=2, buffer=512)
                pygame.mixer.set_num_channels(max(12, pygame.mixer.get_num_channels()))
                # Ambient loops and catch feedback must survive ordinary SFX.
                pygame.mixer.set_reserved(2)
                self.ambient_channel = pygame.mixer.Channel(0)
                self.catch_channel = pygame.mixer.Channel(1)
            except pygame.error as exc:
                self.enabled = False
                logging.getLogger(__name__).warning('Audio unavailable; continuing silently: %s', exc)
        if self.enabled:
            # File decoding and envelope/filter work happen before gameplay.
            # Timing a shake, biting and landing then use already-cached audio.
            for key in sorted(self.SOFT_EFFECTS | set(self.CATCH_SOUNDS.values()) |
                    set(self.BITE_SOUNDS.values()) | {key for key in self.tracks if key.startswith('shake_')} | {'secret_bite','escape_snap'}):
                self.sound(key)
    def sound(self, key):
        if not self.enabled: return None
        if key not in self.cache:
            sound = pygame.mixer.Sound(str(self.root/self.tracks[key]['path']))
            if key in self.SOFT_EFFECTS:
                sound = self.soften(sound)
            self.cache[key] = sound
        return self.cache[key]

    @staticmethod
    def soften(sound):
        """Cache a warm, gently enveloped copy; leave the original asset intact."""
        rate, format, channels = pygame.mixer.get_init()
        if format != -16:
            return sound
        samples = array('h', sound.get_raw())
        frames = len(samples) // channels
        peak = max((abs(value) for value in samples), default=0)
        gain = min(1.0, .38 * 32767 / max(1, peak))
        response = 1 - math.exp(-math.tau * 1800 / rate)
        previous = [0.0] * channels
        for frame in range(frames):
            envelope = min(1, frame / max(1, rate*.015), (frames-1-frame) / max(1, rate*.07))
            for channel in range(channels):
                index = frame * channels + channel
                previous[channel] += response * (samples[index]-previous[channel])
                samples[index] = round(previous[channel] * gain * envelope)
        return pygame.mixer.Sound(buffer=samples.tobytes())
    def play_music(self, key, restart=False):
        if not self.enabled: return
        item = self.tracks[key]
        if item['category'] != 'music': raise ValueError('Not a music track')
        if key == self.current_music and pygame.mixer.music.get_busy() and not restart: return
        pygame.mixer.music.load(str(self.root/item['path']))
        self.current_music = key
        pygame.mixer.music.set_volume(self.music_volume())
        pygame.mixer.music.play(-1 if item['loop'] else 0, fade_ms=1200)
    def play_ambience(self, key):
        if not self.enabled: return
        item = self.tracks[key]
        if item['category'] != 'ambience': raise ValueError('Not ambience')
        if key == self.current_ambience and self.ambient_channel.get_busy(): return
        sound = self.sound(key)
        # SDL fade-in restores the channel's pre-fade volume. Keep the quiet
        # mix on the sound and fade a unity channel, so it cannot become loud.
        sound.set_volume(self.effective_volume(key))
        self.ambient_channel.set_volume(1.0)
        self.ambient_channel.play(sound, loops=-1, fade_ms=1200)
        self.current_ambience = key
    def stop_ambience(self):
        if not self.enabled: return
        self.ambient_channel.stop(); self.current_ambience = None
    def play_sfx(self, key):
        if not self.enabled: return
        item = self.tracks[key]
        if item['category'] != 'sfx': raise ValueError('Not an effect')
        sound = self.sound(key)
        sound.set_volume(self.effective_volume(key))
        return sound.play(fade_ms=12)
    def bite(self, rarity):
        # A bite must stay audible over the last shake note and busy SFX.
        return self.feedback(self.BITE_SOUNDS[rarity.lower()])
    def shake(self, rating, letter):
        """A quiet melodic response to one accepted timing attempt."""
        tone = {'Perfect!':'perfect', 'Good':'good', 'Early':'early', 'Late':'late', 'Wrong key':'early'}.get(rating)
        if tone and letter.lower() in 'qwer':
            return self.play_sfx(f'shake_{tone}_{letter.lower()}')
    def catch(self, rarity):
        """Play the fish's rarity cue once, even when ordinary SFX channels are full."""
        return self.feedback(self.CATCH_SOUNDS[rarity.lower()])

    def escape(self):
        """A short, soft string snap uses the protected feedback channel too."""
        return self.feedback('escape_snap')

    def feedback(self, key):
        if not self.enabled: return None
        sound = self.sound(key)
        sound.set_volume(self.effective_volume(key))
        self.catch_channel.set_volume(1.0)
        self.catch_channel.play(sound, fade_ms=18)
        self.catch_ducking = True
        if self.current_music:
            pygame.mixer.music.set_volume(self.music_volume())
        return self.catch_channel
    def music_volume(self):
        if not self.current_music: return 0.0
        return self.effective_volume(self.current_music) * (.3 if self.catch_ducking else 1.0)

    def effective_volume(self, key):
        item = self.tracks[key]
        trim = self.AMBIENCE_TRIM.get(key, 1.0) if item['category'] == 'ambience' else 1.0
        return item['volume'] * self.master_volume * self.levels[item['category']] * trim

    def set_category(self, category, value):
        if category not in self.levels: raise ValueError('Unknown audio category')
        self.levels[category] = max(0.0, min(1.0, float(value)))
        self._apply_volumes()
    def update(self):
        """Restore music when the catch cue has finished; never restart a track."""
        if not self.enabled or not pygame.mixer.get_init(): return
        if self.catch_ducking and not self.catch_channel.get_busy():
            self.catch_ducking = False
            if self.current_music: pygame.mixer.music.set_volume(self.music_volume())
    def stop(self):
        if not self.enabled or not pygame.mixer.get_init(): return
        pygame.mixer.music.stop(); pygame.mixer.stop()
        self.current_music = self.current_ambience = None
        self.catch_ducking = False
    def set_volume(self, value):
        self.master_volume = max(0.0,min(1.0,float(value)))
        self._apply_volumes()

    def _apply_volumes(self):
        if not self.enabled: return
        for key, sound in self.cache.items():
            sound.set_volume(self.effective_volume(key))
        if self.current_music: pygame.mixer.music.set_volume(self.music_volume())
