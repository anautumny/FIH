"""Legendary bites use real casts, bait and hook timing before entering battle."""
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

from fih.fishing.rules import boss_bite_chance
from fih.app import GameApp
from fih.core.assets import AssetManager
from fih.core.config import Config
from fih.core.data import GameData
from fih.fishing.session import FishingSession
from fih.screens.harbor import HarborState
from fih.screens.abyss import AbyssState
from fih.screens.fishing import FishingState
from fih.screens.boss import BossState
from tests.helpers.legendary_fixture import prepared_progress
from tests.helpers.fishing_pilot import shake_input, shake_session_input


class LegendaryRulesTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = GameData(AssetManager())

    def bite(self, progress, seed=31, spot=None, period=None):
        boss = self.data.fish[self.data.levels[progress.current_region]['boss_id']]
        period = period or ('night' if boss['time'] == 'night' else 'day')
        session = FishingSession(self.data, progress, spot or boss['spot_id'], period, random.Random(seed))
        session.tick(.4, False, period)
        for _ in range(2000):
            shake_session_input(session)
            event = session.tick(1 / 60, False, period)
            if session.state != 'shaking': break
        self.assertNotEqual(session.state, 'shaking')
        return session, event

    def test_preferred_bait_triples_legendary_odds_and_is_available_in_region(self):
        for boss in self.data.fish.values():
            if boss['kind'] not in ('regional_boss','final_boss'):
                continue
            with self.subTest(boss=boss['id']):
                rod = self.data.rods[boss['required_rod_id']]
                bait = self.data.baits[boss['preferred_bait']]
                normal = boss_bite_chance(boss, rod)
                other = boss_bite_chance(boss, rod, dict(bait, id='non_preferred'))
                preferred = boss_bite_chance(boss, rod, bait)
                self.assertGreater(preferred, normal)
                self.assertLess(preferred, 1)
                self.assertGreater(normal, 0)
                self.assertAlmostEqual((preferred / (1 - preferred)) / (other / (1 - other)), 3)
                self.assertLessEqual(bait['available_from_level'], list(self.data.levels).index(boss['level_id']) + 1)

    def test_actual_cast_samples_match_chance_and_bait_improves_encounters(self):
        rates = []
        for equipped in (False, True):
            p = prepared_progress(self.data)
            p.weather_seed = 0
            if equipped:
                p.equipped_bait, p.bait_quantities = 'worm', {'worm': 2000}
            catches = 0
            for seed in range(2000):
                session, event = self.bite(p, seed)
                self.assertEqual(event, 'bite')
                catches += session.species['kind'] in ('regional_boss','final_boss')
            rate = catches / 2000
            from fih.world.clock import WorldClock
            clock = WorldClock(p)
            expected = boss_bite_chance(self.data.fish['ancient_catfish'], self.data.rods[p.equipped_rod],
                self.data.baits['worm'] if equipped else None, time=clock.period, season=clock.season, weather=clock.weather)
            self.assertAlmostEqual(rate, expected, delta=.03)
            rates.append(rate)
        self.assertGreater(rates[1], rates[0])

    def test_legendary_hook_consumes_one_bait_without_awarding_trophy_or_regular_fish(self):
        p = prepared_progress(self.data)
        p.equipped_bait, p.bait_quantities = 'worm', {'worm': 1}
        before = dict(p.discoveries)
        session, event = self.bite(p)
        self.assertEqual((event, session.species['id']), ('bite', 'ancient_catfish'))
        self.assertEqual(p.bait_quantities['worm'], 0)
        self.assertIsNone(p.equipped_bait)
        self.assertTrue(session.hook())
        self.assertEqual(session.state, 'boss_hooked')
        self.assertIsNone(session.reel)
        self.assertFalse(session.hook())
        self.assertIsNone(session.tick(100, True, 'day'))
        self.assertEqual(p.discoveries, before)
        self.assertFalse(p.inventory_fish)
        self.assertFalse(p.captured_bosses)

    def test_missed_legendary_hook_escapes_without_award(self):
        p = prepared_progress(self.data)
        session, _ = self.bite(p)
        self.assertEqual(session.species['rarity'], 'legendary')
        self.assertEqual(session.tick(3.1, False, 'day'), 'escaped')
        self.assertFalse(session.hook())
        self.assertFalse(p.captured_bosses)
        self.assertNotIn('ancient_catfish', p.discoveries)

    def test_rod_and_spot_gates_cannot_be_bypassed_by_preferred_bait(self):
        for condition in ('rod', 'spot'):
            with self.subTest(condition=condition):
                p = prepared_progress(self.data, 'level_01')
                boss = self.data.fish[self.data.levels[p.current_region]['boss_id']]
                p.equipped_bait = boss['preferred_bait']
                p.bait_quantities[p.equipped_bait] = 100
                spot, period = boss['spot_id'], 'day'
                if condition == 'rod': p.equipped_rod = 'wooden_rod'
                if condition == 'spot': spot = 'harbor_pier'
                for seed in range(50):
                    session, event = self.bite(p, seed, spot, period)
                    self.assertEqual(event, 'bite')
                    self.assertNotIn(session.species['kind'], ('regional_boss','final_boss'))

    def test_empty_abyss_cast_keeps_bait_and_permanent_progress(self):
        p = prepared_progress(self.data, 'final_boss')
        p.equipped_bait, p.bait_quantities = 'mystic_bait', {'mystic_bait': 1}
        before = dict(p.discoveries)
        session, event = self.bite(p, seed=0)
        self.assertEqual(event, 'no_bite')
        self.assertTrue(session.empty)
        self.assertFalse(session.hook())
        self.assertEqual(p.bait_quantities['mystic_bait'], 1)
        self.assertEqual(p.equipped_bait, 'mystic_bait')
        self.assertEqual(p.discoveries, before)


class LegendaryInputTests(unittest.TestCase):
    def test_all_six_bosses_require_cast_bite_and_hook_and_return_to_their_shore(self):
        with tempfile.TemporaryDirectory() as directory:
            app = GameApp(Config(window_size=(480, 270), audio_enabled=False,
                                 save_path=Path(directory) / 'progress.json'))
            try:
                def press(key):
                    app.handle_events([pygame.event.Event(pygame.KEYDOWN, key=key)])
                for region in app.data.levels:
                    with self.subTest(region=region):
                        p = app.progress = prepared_progress(app.data, region)
                        boss = app.data.fish[app.data.levels[region]['boss_id']]
                        p.equipped_bait = boss['preferred_bait']
                        p.bait_quantities[p.equipped_bait] = 1
                        app.states.reset(AbyssState(app) if region == 'final_boss' else HarborState(app))
                        shore = app.states.current
                        zone = next(z for z in app.world.map['fishing_zones'] if z['id'] == boss['spot_id'])
                        shore.player.x = p.player_x = (zone['x_min'] + zone['x_max']) / 2
                        shore.camera = app.world.camera_for(shore.player.x)
                        with patch.object(app.ui, 'label', wraps=app.ui.label) as labels:
                            app.render()
                        local = app.data.regional_fish(region)
                        found = sum(f['id'] in p.discoveries for f in local)
                        level = list(app.data.levels).index(region) + 1
                        shown = [call.args[1] for call in labels.call_args_list]
                        self.assertIn(f'Level {level}', shown)
                        self.assertIn(f'Index {found}/{len(local)}', shown)
                        press(pygame.K_f)
                        fishing = app.states.current
                        self.assertIsInstance(fishing, FishingState)
                        self.assertEqual(fishing.session.state, 'casting')
                        fishing.session.rng.seed(31)
                        with patch.object(app.audio, 'bite', wraps=app.audio.bite) as bite_audio:
                            for _ in range(1000):
                                shake_input(app)
                                app.states.update(1 / 60)
                                if fishing.session.state == 'bite': break
                            bite_audio.assert_called_once_with('legendary')
                        self.assertEqual(fishing.session.species['id'], boss['id'])
                        self.assertEqual(app.saves.load().bait_quantities[boss['preferred_bait']], 0)
                        app.render()
                        press(pygame.K_f)
                        self.assertIs(app.states.current, fishing)
                        self.assertEqual(fishing.session.state, 'bite')
                        press(pygame.K_SPACE)
                        self.assertIsInstance(app.states.current, BossState)
                        battle = app.states.current
                        press(pygame.K_f)
                        self.assertIs(app.states.current, battle)
                        self.assertEqual(app.states.current.boss_id, boss['id'])
                        self.assertEqual(len(app.states.stack), 2)
                        self.assertNotIn(boss['id'], p.captured_bosses)
                        self.assertFalse(p.inventory_fish)
                        app.render()
                        press(pygame.K_q)
                        self.assertIs(app.states.current, shore)
                        self.assertIsNone(shore.player.action)
            finally:
                app.close()
