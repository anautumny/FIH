"""Quiet mix, saved sound preferences, relaxed time and deterministic weather."""
import copy
import os
from pathlib import Path
import random
import tempfile
import unittest
from unittest.mock import patch

os.environ['SDL_VIDEODRIVER'] = 'dummy'
os.environ['SDL_AUDIODRIVER'] = 'dummy'
os.environ['PYGAME_HIDE_SUPPORT_PROMPT'] = '1'
import pygame

from fih.audio.manager import AudioManager
from fih.app import GameApp
from fih.core.config import Config
from fih.core.save import Progress
from fih.core.settings import SoundSettings
from fih.world.clock import WorldClock, weather_for_slot
from fih.screens.harbor import HarborState
from fih.screens.overlays import SoundState


class AtmosphereClockTests(unittest.TestCase):
    def test_full_day_is_thirty_minutes_and_negative_time_is_ignored(self):
        p = Progress(time_minutes=0)
        clock = WorldClock(p)
        clock.advance(1800)
        self.assertEqual((p.day, p.time_minutes), (2, 0))
        clock.advance(-100)
        self.assertEqual((p.day, p.time_minutes), (2, 0))

    def test_six_phases_preserve_day_night_fishing_boundaries(self):
        p = Progress()
        clock = WorldClock(p)
        for minutes, phase, period in ((239, 'night', 'night'), (240, 'predawn', 'night'),
            (359, 'predawn', 'night'), (360, 'morning', 'day'), (600, 'day', 'day'),
            (900, 'afternoon', 'day'), (1020, 'sunset', 'day'), (1199, 'sunset', 'day'), (1200, 'night', 'night')):
            p.time_minutes = minutes
            self.assertEqual((clock.phase, clock.period), (phase, period))
        p.time_minutes = 300
        self.assertEqual(clock.sky_blend, ('night', 'morning', .5))

    def test_seasons_roll_over_from_saved_day_and_year(self):
        p = Progress()
        clock = WorldClock(p)
        for day, season, season_day, year in ((1, 'spring', 1, 1), (5, 'spring', 5, 1),
                (6, 'summer', 1, 1), (10, 'summer', 5, 1), (11, 'autumn', 1, 1),
                (15, 'autumn', 5, 1), (16, 'winter', 1, 1), (20, 'winter', 5, 1), (21, 'spring', 1, 2)):
            p.day = day
            self.assertEqual((clock.season, clock.season_day, clock.year), (season, season_day, year))
        p.day, p.time_minutes = 5, 1439
        self.assertEqual(clock.season_minutes_remaining, 1)
        clock.advance(1.25)
        self.assertEqual((clock.season, clock.season_minutes_remaining), ('summer', 5 * 1440))

    def test_weather_is_repeatable_seasonal_and_does_not_use_global_rng(self):
        before = random.getstate()
        spring = [weather_for_slot((year * 20 + day) * 4 + hour, 'level_01')
                  for year in range(20) for day in range(5) for hour in range(4)]
        summer = [weather_for_slot((year * 20 + day) * 4 + hour, 'level_01')
                  for year in range(20) for day in range(5, 10) for hour in range(4)]
        self.assertGreater(spring.count('drizzle'), summer.count('drizzle') * 2)
        p = Progress(day=35, time_minutes=765)
        one, restored = WorldClock(p), WorldClock(copy.deepcopy(p))
        self.assertEqual((one.weather, one.weather_blend), (restored.weather, restored.weather_blend))
        self.assertEqual(random.getstate(), before)
        self.assertTrue(all(weather_for_slot(slot, 'final_boss') == 'clear' for slot in range(224)))

    def test_phase_skip_cycles_and_keeps_resources(self):
        p = Progress(time_minutes=0, gold=100)
        clock = WorldClock(p)
        for phase in ('predawn', 'morning', 'day', 'afternoon', 'sunset', 'night', 'predawn'):
            clock.skip_phase()
            self.assertEqual(clock.phase, phase)
        self.assertEqual((p.day, p.time_minutes, p.gold), (2, 240, 100))
        clock.skip()
        self.assertEqual((clock.period, p.time_minutes), ('day', 480))

    def test_weather_fade_and_particles_are_continuous_across_midnight(self):
        p = Progress(day=29, time_minutes=0)
        clock = WorldClock(p)
        self.assertEqual(clock.weather_blend[2], 0)
        p.time_minutes = 15
        self.assertAlmostEqual(clock.weather_blend[2], .5)
        p.time_minutes = 30
        self.assertEqual(clock.weather_blend[2], 1)
        p.time_minutes = 1439.5
        before = clock.effect_seconds
        clock.advance(1)
        self.assertAlmostEqual(clock.effect_seconds - before, 1)


class QuietAudioTests(unittest.TestCase):
    def setUp(self):
        self.audio = AudioManager()

    def tearDown(self):
        self.audio.stop()
        pygame.mixer.quit()

    def test_soft_defaults_and_single_sound_ambience_gain(self):
        audio = self.audio
        audio.play_music('balaring_harbor')
        audio.play_ambience('ocean_waves')
        self.assertAlmostEqual(audio.music_volume(), .55 * .45)
        self.assertAlmostEqual(audio.effective_volume('ocean_waves'), .35 * .30 * .45)
        self.assertAlmostEqual(audio.sound('ocean_waves').get_volume(), audio.effective_volume('ocean_waves'), delta=.01)
        audio.set_volume(.5)
        self.assertAlmostEqual(audio.sound('ocean_waves').get_volume(), .35 * .30 * .45 * .5, delta=.01)
        audio.set_category('ambience', .6)
        self.assertAlmostEqual(audio.sound('ocean_waves').get_volume(), .35 * .60 * .45 * .5, delta=.01)

    def test_category_adjustment_preserves_catch_channel_and_ducking(self):
        audio = self.audio
        audio.play_music('balaring_harbor')
        channel = audio.catch('legendary')
        sound = channel.get_sound()
        with patch('pygame.mixer.music.load', side_effect=AssertionError('Music restarted')):
            audio.set_category('music', .25)
            self.assertIs(channel.get_sound(), sound)
            self.assertAlmostEqual(audio.music_volume(), .55 * .25 * .3)
            audio.set_category('sfx', .5)
            self.assertIs(channel.get_sound(), sound)
            audio.set_volume(0)
            self.assertEqual(audio.music_volume(), 0)
            audio.set_volume(1)
            channel.stop()
            audio.update()
            self.assertAlmostEqual(audio.music_volume(), .55 * .25)

    def test_fade_cannot_restore_loud_waves_or_override_volume_changes(self):
        audio = self.audio
        audio.play_music('balaring_harbor')
        audio.play_ambience('ocean_waves')
        audio.set_volume(.5)
        pygame.time.wait(1400)
        self.assertEqual(audio.ambient_channel.get_volume(), 1)
        self.assertAlmostEqual(audio.sound('ocean_waves').get_volume(), .35 * .30 * .45 * .5, delta=.01)
        self.assertAlmostEqual(pygame.mixer.music.get_volume(), .55 * .45 * .5, delta=.01)
        audio.set_volume(0)
        self.assertEqual(audio.sound('ocean_waves').get_volume(), 0)
        self.assertEqual(pygame.mixer.music.get_volume(), 0)

    def test_sound_settings_reload_and_failed_atomic_write_preserves_file(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / 'sound.json'
            settings = SoundSettings(path)
            self.audio.set_category('music', .2)
            self.assertTrue(settings.save(self.audio))
            self.assertEqual(SoundSettings(path).values['music'], .2)
            original = path.read_bytes()
            with patch('fih.core.settings.os.replace', side_effect=OSError('Read only')):
                self.assertFalse(settings.save(self.audio))
            self.assertEqual(path.read_bytes(), original)
            self.assertFalse(list(Path(directory).glob('*.tmp')))
            path.write_text('{"music": NaN}')
            self.assertEqual(SoundSettings(path).values['music'], .45)


class AtmosphereInputTests(unittest.TestCase):
    def setUp(self):
        self.directory = tempfile.TemporaryDirectory()
        self.config = Config(window_size=(480, 270), audio_enabled=False,
                             save_path=Path(self.directory.name) / 'progress.json')
        self.app = GameApp(self.config)
        self.app.progress = Progress(player_x=645)
        self.app.states.reset(HarborState(self.app))

    def tearDown(self):
        self.app.close()
        self.directory.cleanup()

    def press(self, key):
        self.app.handle_events([pygame.event.Event(pygame.KEYDOWN, key=key)])

    def test_sound_rows_mouse_keyboard_and_saved_profile(self):
        screen = SoundState(self.app)
        self.app.states.push(screen)
        self.press(pygame.K_DOWN)
        self.press(pygame.K_LEFT)
        self.assertAlmostEqual(self.app.audio.levels['music'], .35)
        self.app.handle_events([pygame.event.Event(pygame.MOUSEBUTTONDOWN, button=1,
                                                   pos=screen.plus_rects[2].center)])
        self.assertAlmostEqual(self.app.audio.levels['ambience'], .4)
        self.press(pygame.K_SPACE)
        expected = dict(self.app.audio.levels)
        self.app.render()
        self.app.close()
        self.app = GameApp(self.config)
        self.assertEqual(self.app.audio.levels, expected)
        self.assertEqual(self.app.audio.master_volume, 0)
        self.assertEqual(len(screen.minus_rects), 4)
        for minus, plus in zip(screen.minus_rects, screen.plus_rects):
            self.assertFalse(minus.colliderect(plus))
            self.assertLess(plus.bottom, screen.preview_rect.top)

    def test_new_phase_key_saves_and_help_freezes_environment(self):
        shore = self.app.states.current
        self.press(pygame.K_n)
        self.assertEqual(shore.time.phase, 'day')
        self.assertEqual(self.app.saves.load().time_minutes, 600)
        before = self.app.progress.to_dict()
        self.press(pygame.K_F1)
        self.app.states.update(100)
        self.assertEqual(self.app.progress.to_dict(), before)

    def test_sky_transition_cache_and_hud_remain_readable_in_all_weather(self):
        shore = self.app.states.current
        self.app.render()
        hud_text = self.app.states.current.REGION_HUD_RECT.inflate(-10, -8)
        original = pygame.image.tobytes(self.app.canvas.subsurface(hud_text), 'RGB')
        with patch('pygame.image.load', side_effect=AssertionError('Per-frame asset load')):
            for minutes in (0, 300, 480, 720, 960, 1080, 1260):
                self.app.progress.time_minutes = minutes
                self.app.render()
            self.assertEqual(pygame.image.tobytes(self.app.canvas.subsurface(hud_text), 'RGB'), original)
            self.app.progress.time_minutes = 300
            sky, light = self.app.world.clock_background(shore.time)
            same_sky, same_light = self.app.world.clock_background(shore.time)
            self.assertIs(sky, same_sky)
            self.assertIs(light, same_light)
        for season in ('Spring', 'Summer', 'Autumn / Fall', 'Winter'):
            self.assertLessEqual(self.app.ui.small.size(season)[0], 160)
