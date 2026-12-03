"""Five-day seasons, additive eligibility and discovery-only preference details."""
import copy
import itertools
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

from fih.fishing.rules import bite_distribution, boss_bite_chance, preference_multiplier, roll_bite
from fih.app import GameApp
from fih.core.assets import AssetManager
from fih.core.config import Config
from fih.core.data import GameData
from fih.gameplay.economy import Economy
from fih.fishing.session import FishingSession
from fih.gameplay.progression import Progression
from fih.core.save import Progress
from fih.world.clock import SEASONS, WorldClock
from fih.world.weather import WEATHER_TYPES
from fih.screens.harbor import HarborState
from fih.screens.index import FishIndexState
from fih.screens.economy import EconomyState
from tests.helpers.fishing_pilot import shake_session_input
from tests.helpers.legendary_fixture import prepared_progress


class PreferenceRuleTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = GameData(AssetManager())

    def test_each_preference_increases_odds_and_all_four_stack_without_mismatch_penalties(self):
        fish = dict(self.data.fish['sardine'])
        control = dict(fish, id='control', preferred_bait=None, preferred_time=None,
                       preferred_season=None, preferred_weather=None)
        rod, bait = self.data.rods['wooden_rod'], self.data.baits['worm']
        before = copy.deepcopy(fish)

        def odds(bait=None, time=None, season=None, weather=None):
            pairs = dict((f['id'], chance) for f, chance in bite_distribution(
                (fish, control), rod, bait, 'level_01', 'harbor_pier', time, season=season, weather=weather))
            return pairs['sardine'] / pairs['control']

        self.assertEqual(odds(), 1)
        self.assertEqual(odds(time='night', season='winter', weather='fog'), 1)
        self.assertAlmostEqual(odds(bait=bait), 3)
        self.assertAlmostEqual(odds(time='day'), 1.5)
        self.assertAlmostEqual(odds(season='spring'), 2)
        self.assertAlmostEqual(odds(weather='clear'), 1.5)
        self.assertAlmostEqual(odds(bait, 'day', 'spring', 'clear'), 13.5)
        self.assertEqual(fish, before)

    def test_every_regular_species_remains_available_in_every_season_weather_and_time(self):
        rod = self.data.rods['leviathan_rod']
        for fish in self.data.fish.values():
            if fish['kind'] != 'regular': continue
            for season, weather, period in itertools.product(SEASONS, WEATHER_TYPES, ('day', 'night')):
                distribution = bite_distribution(self.data.fish.values(), rod, None,
                    fish['level_id'], fish['spot_id'], period, season=season, weather=weather)
                chances = {f['id']: p for f, p in distribution}
                self.assertGreater(chances[fish['id']], 0)
                self.assertAlmostEqual(sum(chances.values()), 1)

    def test_legendary_preferences_stack_but_core_requirements_still_apply(self):
        for boss in self.data.fish.values():
            if boss['kind'] not in ('regional_boss','final_boss'): continue
            rod, bait = self.data.rods[boss['required_rod_id']], self.data.baits[boss['preferred_bait']]
            neutral_bait = dict(bait, id='other')
            baseline = boss_bite_chance(boss, rod, neutral_bait)
            boosted = boss_bite_chance(boss, rod, bait, time=boss['preferred_time'],
                season=boss['preferred_season'], weather=boss['preferred_weather'])
            self.assertAlmostEqual((boosted / (1 - boosted)) / (baseline / (1 - baseline)), 13.5)
            p = prepared_progress(self.data, boss['level_id'])
            rules = Progression(self.data, p, lambda _: True)
            for period in ('day', 'night'):
                self.assertTrue(rules.boss_ready(boss['id'], boss['spot_id'], period))
            p.equipped_rod = None
            self.assertFalse(rules.boss_ready(boss['id'], boss['spot_id'], 'night'))

    def test_real_bite_passes_current_conditions_and_does_not_mutate_base_weights(self):
        p = Progress(day=6, time_minutes=480, weather_seed=123)
        before = [f['base_bite_weight'] for f in self.data.fish.values()]
        session = FishingSession(self.data, p, 'harbor_pier', 'day', random.Random(2))
        with patch('fih.fishing.session.roll_bite', wraps=roll_bite) as roll:
            for _ in range(2000):
                shake_session_input(session)
                session.tick(1 / 60, False, 'day')
                if session.state == 'bite': break
        self.assertEqual(session.state, 'bite')
        self.assertEqual(roll.call_args.args[5], 'day')
        self.assertEqual(roll.call_args.kwargs, {'season': 'summer', 'weather': WorldClock(p).weather})
        self.assertEqual([f['base_bite_weight'] for f in self.data.fish.values() if not f.get('expansion')], [25, 25, 28, 15, 7, 10] * 5 + [10])
        self.assertEqual([f['base_bite_weight'] for f in self.data.fish.values()], before)

    def test_every_species_has_a_valid_unique_short_clue_and_four_preferences(self):
        hints = set()
        for fish in self.data.fish.values():
            if fish['kind'] in ('secret','trash'):
                self.assertTrue(all(fish[key]=='any' for key in ('preferred_bait','preferred_season','preferred_weather','preferred_time')))
                hints.add(fish['discovery_hint'])
                continue
            self.assertIn(fish['preferred_season'], SEASONS)
            self.assertIn(fish['preferred_weather'], WEATHER_TYPES)
            self.assertIn(fish['preferred_time'], ('day', 'night'))
            self.assertIn(fish['preferred_bait'], self.data.baits)
            self.assertLessEqual(len(fish['discovery_hint']), 140)
            hints.add(fish['discovery_hint'])
        self.assertEqual(len(hints), len(self.data.fish))


class DiscoveryPreferenceTests(unittest.TestCase):
    def setUp(self):
        self.directory = tempfile.TemporaryDirectory()
        self.app = GameApp(Config(window_size=(480, 270), audio_enabled=False,
            save_path=Path(self.directory.name) / 'progress.json'))
        self.app.progress = Progress()
        self.app.states.reset(HarborState(self.app))

    def tearDown(self):
        self.app.close()
        self.directory.cleanup()

    def test_all_uncaught_fish_hide_exact_details_until_discovered(self):
        for region in self.app.data.levels:
            p = self.app.progress = prepared_progress(self.app.data, region)
            for fish in self.app.data.regional_fish(region): p.discoveries.pop(fish['id'], None)
            index = FishIndexState(self.app)
            for row in index.rows:
                fish = self.app.data.fish[row['id']]
                self.assertEqual(row['name'], 'Undiscovered fish')
                self.assertEqual(row['status'], 'Uncaught')
                self.assertEqual(row['description'], 'Clue\n' + fish['discovery_hint'])
                for label in ('Preferred', 'Weight:', 'kg', 'Time:', 'Rod:', 'Spot:'):
                    self.assertNotIn(label, row['description'])
                p.discoveries[fish['id']] = 1
            index.rebuild()
            for row in index.rows:
                self.assertEqual(row['name'], self.app.data.fish[row['id']]['name'])
                for label in ('Preferred bait:', 'Preferred season:', 'Preferred time:', 'Preferred weather:', 'Weight:'):
                    self.assertIn(label, row['description'])

    def test_selling_catches_keeps_discovered_details_and_bait_shop_does_not_spoil_uncaught_fish(self):
        p = self.app.progress
        shop = EconomyState(self.app, 'bait')
        self.assertFalse(any('Attracts:' in row['description'] for row in shop.rows))
        p.discoveries['sardine'] = 1
        p.inventory_fish = [{'fish_id': 'sardine', 'weight_kg': .3}]
        Economy(self.app.data, p, self.app.saves.save).sell()
        index = FishIndexState(self.app)
        self.assertIn('Preferred season: Spring', index.rows[0]['description'])
        shop.rebuild()
        worm = next(row for row in shop.rows if row['id'] == 'worm')
        self.assertIn('Attracts: Sardine', worm['description'])
        self.assertNotIn('Ancient Catfish', worm['description'])
        self.assertEqual(self.app.saves.load().discoveries['sardine'], 1)


if __name__ == '__main__':
    unittest.main()
