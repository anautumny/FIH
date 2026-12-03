"""Six-weather selection, stable effects, wet scenery and unobscured HUD."""
import os
from pathlib import Path
import random
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import PropertyMock, patch

os.environ['SDL_VIDEODRIVER'] = 'dummy'
os.environ['SDL_AUDIODRIVER'] = 'dummy'
os.environ['PYGAME_HIDE_SUPPORT_PROMPT'] = '1'
import pygame

from fih.app import GameApp
from fih.core.config import Config
from fih.world.environment import WeatherRenderer
from fih.core.save import Progress
from fih.screens.harbor import HarborState
from fih.world.clock import WorldClock, weather_for_slot
from fih.world.weather import WEATHER_TYPES, WEATHER_LABELS, RAIN, WET, strength, lightning


class WeatherEffectTests(unittest.TestCase):
    def setUp(self):
        self.directory = tempfile.TemporaryDirectory()
        self.app = GameApp(Config(audio_enabled=False, window_size=(480, 270),
            save_path=Path(self.directory.name) / 'progress.json'))
        self.app.progress = Progress(player_x=645)
        self.app.states.reset(HarborState(self.app))

    def tearDown(self):
        self.app.close()
        self.directory.cleanup()

    def test_all_six_weather_types_remain_possible_in_every_season_and_region(self):
        rng = random.getstate()
        for region in list(self.app.data.levels)[:5]:
            for day in (1, 6, 11, 16):
                outcomes = {weather_for_slot((day - 1) * 4 + 2, region, seed) for seed in range(500)}
                self.assertEqual(outcomes, set(WEATHER_TYPES))
        self.assertEqual(random.getstate(), rng)

    def test_effect_blending_has_exact_endpoints_and_all_precipitation_wets_props(self):
        clock = self.app.states.current.time
        for weather in WEATHER_TYPES:
            with patch.object(WorldClock, 'weather_blend', new_callable=PropertyMock) as blend:
                blend.return_value = ('clear', weather, 0)
                self.assertEqual(strength(clock, RAIN), 0)
                blend.return_value = ('clear', weather, .5)
                self.assertAlmostEqual(strength(clock, RAIN), RAIN.get(weather, 0) / 2)
                blend.return_value = (weather, weather, 1)
                self.assertEqual(self.app.world.art.context(clock)[1], 3 if weather in WET else 0)

    def test_all_effects_are_distinct_deterministic_and_animate_without_global_rng(self):
        renderer = WeatherRenderer()
        snapshots = set()
        before = random.getstate()
        for weather in WEATHER_TYPES:
            clock = SimpleNamespace(weather_blend=(weather, weather, 1), effect_seconds=90,
                                    season='spring', progress=self.app.progress)
            def picture():
                surface = pygame.Surface((480, 270))
                surface.fill((134, 161, 156))
                renderer.draw(surface, clock, water_at=lambda x, y: True)
                return pygame.image.tobytes(surface, 'RGB')
            first = picture()
            self.assertEqual(first, picture())
            snapshots.add(first)
            clock.effect_seconds += .5
            if weather != 'clear': self.assertNotEqual(first, picture())
        self.assertEqual(len(snapshots), 6)
        self.assertEqual(random.getstate(), before)

    def test_lightning_is_one_brief_bounded_event_and_frozen_time_is_stable(self):
        for cycle in range(12):
            samples = [lightning(cycle * 24 + step / 100, 'level_01')[0] for step in range(2400)]
            active = [i for i, value in enumerate(samples) if value > 0]
            self.assertGreater(len(active), 0)
            self.assertLessEqual(len(active), 66)
            self.assertEqual(active, list(range(active[0], active[-1] + 1)))
            self.assertTrue(all(0 <= value <= 1 for value in samples))
        self.assertEqual(lightning(100, 'level_01'), lightning(100, 'level_01'))

    def test_weather_labels_icons_and_hud_stay_readable_including_lightning(self):
        shore = self.app.states.current
        shore.status_detail = 2
        self.assertEqual(set(self.app.ui.status_icons.weather), set(WEATHER_TYPES))
        self.assertEqual(set(WEATHER_LABELS.values()), {'Clear', 'Raining', 'Cloudy', 'Storming', 'Thunder', 'Foggy'})
        icons = {pygame.image.tobytes(icon, 'RGBA') for icon in self.app.ui.status_icons.weather.values()}
        self.assertEqual(len(icons), 6)
        self.app.render()  # Populate shared panels before checking repeated draws.
        expected = None
        with patch.object(WorldClock, 'weather_blend', new_callable=PropertyMock) as blend, \
             patch.object(WorldClock, 'weather', new_callable=PropertyMock) as current, \
             patch('fih.world.environment.lightning', return_value=(1., 180)), \
             patch('pygame.mouse.get_pos', return_value=(0, 0)), \
             patch('pygame.image.load', side_effect=AssertionError('Per-frame load')):
            for weather in WEATHER_TYPES:
                blend.return_value, current.return_value = (weather, weather, 1), weather
                with patch.object(self.app.ui, 'label', wraps=self.app.ui.label) as labels:
                    self.app.render()
                self.assertIn(WEATHER_LABELS[weather], [call.args[1] for call in labels.call_args_list])
                # Nine-slice corners are transparent; compare the lettering's
                # opaque panel interior, which weather must never tint.
                frame = pygame.image.tobytes(self.app.canvas.subsurface(shore.REGION_HUD_RECT.inflate(-6, -6)), 'RGB')
                if expected is None: expected = frame
                self.assertEqual(frame, expected)
                self.assertLess(self.app.ui.small.size(WEATHER_LABELS[weather])[0], 160)

    def test_winter_highland_precipitation_differs_without_changing_source_art(self):
        renderer = WeatherRenderer()
        pictures = []
        for season in ('summer', 'winter'):
            clock = SimpleNamespace(weather_blend=('storm', 'storm', 1), effect_seconds=80,
                                    season=season, progress=SimpleNamespace(current_region='level_04'))
            surface = pygame.Surface((480, 270))
            renderer.draw(surface, clock)
            pictures.append(pygame.image.tobytes(surface, 'RGB'))
        self.assertNotEqual(*pictures)


if __name__ == '__main__':
    unittest.main()
