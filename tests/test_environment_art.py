"""Material caching, original sprite geometry and condition-responsive scenery."""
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

from fih.app import GameApp
from fih.core.config import Config
from fih.core.save import Progress
from fih.screens.harbor import HarborState
from fih.screens.abyss import AbyssState
from tests.helpers.legendary_fixture import prepared_progress


class EnvironmentArtTests(unittest.TestCase):
    def setUp(self):
        self.directory = tempfile.TemporaryDirectory()
        self.app = GameApp(Config(audio_enabled=False, window_size=(480, 270),
            save_path=Path(self.directory.name) / 'progress.json'))
        self.app.progress = Progress(player_x=348)
        self.app.states.reset(HarborState(self.app))

    def tearDown(self):
        self.app.close()
        self.directory.cleanup()

    def test_variants_preserve_every_regional_prop_alpha_size_and_original(self):
        for region in self.app.data.levels:
            art = self.app.get_world(region).art
            for image in list(art.sources):
                original = pygame.image.tobytes(image, 'RGBA')
                for season, wet, night in (('spring', 0, 0), ('autumn', 3, 4), ('winter', 0, 2)):
                    variant = art.variant(image, (season, wet, night))
                    self.assertEqual(variant.get_size(), image.get_size())
                    self.assertEqual(pygame.image.tobytes(variant, 'RGBA')[3::4], original[3::4])
                    self.assertIs(variant, art.variant(image, (season, wet, night)))
                self.assertEqual(pygame.image.tobytes(image, 'RGBA'), original)

    def test_foliage_seasons_wet_wood_and_night_windows_change_independently(self):
        art = self.app.world.art
        foliage = next(image for image, path in art.sources.items() if 'mangrove' in path)
        seasons = [pygame.image.tobytes(art.variant(foliage, (s, 0, 0)), 'RGBA')
                   for s in ('spring', 'summer', 'autumn', 'winter')]
        self.assertEqual(len(set(seasons)), 4)
        shop = self.app.assets.image('assets/environments/balaring_harbor/enhanced/buildings/rod_shop.png')
        variants = [pygame.image.tobytes(art.variant(shop, context), 'RGBA')
                    for context in (('spring', 0, 0), ('spring', 3, 0), ('spring', 0, 4))]
        self.assertEqual(len(set(variants)), 3)

    def test_polished_shop_keeps_the_approved_native_mask_and_palette(self):
        original = self.app.assets.image('assets/environments/balaring_harbor/enhanced/buildings/rod_shop.png')
        polished = self.app.world.art.polished_shop
        self.assertEqual(original.get_size(), polished.get_size())
        before, after = (pygame.image.tobytes(image, 'RGBA') for image in (original, polished))
        self.assertEqual(before[3::4], after[3::4])
        self.assertNotEqual(before, after)
        def palette(data):
            values = iter(data)
            return {color for color in zip(values, values, values, values) if color[3]}
        self.assertTrue(palette(after).issubset(palette(before)))

    def test_draw_is_deterministic_and_does_not_change_progress_rng_or_reload_assets(self):
        self.app.render()
        expected = pygame.image.tobytes(self.app.canvas, 'RGB')
        progress = self.app.progress.to_dict()
        rng = random.getstate()
        with patch('pygame.image.load', side_effect=AssertionError('Per-frame asset load')):
            self.app.render()
        self.assertEqual(pygame.image.tobytes(self.app.canvas, 'RGB'), expected)
        self.assertEqual(self.app.progress.to_dict(), progress)
        self.assertEqual(random.getstate(), rng)

    def test_abyss_scenery_stays_night_without_terrestrial_weather_or_seasons(self):
        self.app.progress = prepared_progress(self.app.data, 'final_boss')
        self.app.states.reset(AbyssState(self.app))
        shore = self.app.states.current
        self.assertIsNone(shore.environment_clock)
        pictures = []
        for day in (1, 6, 11, 16):
            self.app.progress.day, self.app.progress.time_minutes = day, 720
            surface = pygame.Surface((480, 270))
            self.app.world.draw(surface, 0, player=shore.player, phase='night')
            pictures.append(pygame.image.tobytes(surface, 'RGB'))
        self.assertEqual(len(set(pictures)), 1)


if __name__ == '__main__':
    unittest.main()
