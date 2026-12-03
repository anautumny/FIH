"""Thirty-fish boundary, full-bag casting gates, selling and legacy saves."""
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

from fih.app import GameApp
from fih.core.config import Config
from fih.gameplay.economy import Economy
from fih.fishing.session import FishingSession
from fih.gameplay.inventory import fish_bag_full
from fih.core.save import Progress
from fih.screens.bag import BagState
from fih.screens.economy import EconomyState
from fih.screens.fishing import FishingState
from fih.screens.harbor import HarborState
from tests.helpers.fishing_pilot import shake_input
from tests.helpers.legendary_fixture import prepared_progress


class FishBagCapacityTests(unittest.TestCase):
    def setUp(self):
        self.directory = tempfile.TemporaryDirectory()
        self.app = GameApp(Config(window_size=(480, 270), audio_enabled=False,
            save_path=Path(self.directory.name) / 'progress.json'))
        self.app.progress = Progress(player_x=645, discoveries={'sardine': 29},
            inventory_fish=[{'fish_id': 'sardine', 'weight_kg': .3} for _ in range(29)],
            bait_quantities={'worm': 3}, equipped_bait='worm')
        self.app.states.reset(HarborState(self.app))
        self.shore = self.app.states.current

    def tearDown(self):
        self.app.close()
        self.directory.cleanup()

    def press(self, key):
        self.app.handle_events([pygame.event.Event(pygame.KEYDOWN, key=key),
                                pygame.event.Event(pygame.KEYUP, key=key)])

    def fill(self, count=30):
        self.app.progress.inventory_fish = [{'fish_id': 'sardine', 'weight_kg': .3} for _ in range(count)]

    def test_fish_usage_is_separate_from_equipment_and_gear_uses_no_fish_slots(self):
        self.app.progress.owned_rods.append('copper_rod')
        self.press(pygame.K_i)
        bag = self.app.states.current
        self.assertIsInstance(bag, BagState)
        for tab in bag.TABS:
            bag.switch_tab(tab)
            with patch.object(self.app.ui, 'label', wraps=self.app.ui.label) as labels:
                self.app.render()
            shown = [call.args[1] for call in labels.call_args_list]
            self.assertIn('Bag', shown)
            self.assertFalse(any('29/30' in label for label in shown))
        self.assertFalse(fish_bag_full(self.app.progress))
        self.fill()
        self.press(pygame.K_ESCAPE)
        self.press(pygame.K_BACKQUOTE)
        with patch.object(self.app.ui, 'label', wraps=self.app.ui.label) as labels:
            self.app.render()
        self.assertIn('Inventory 30/30', [call.args[1] for call in labels.call_args_list])

    def test_thirtieth_catch_is_saved_once_and_the_next_cast_is_blocked(self):
        self.press(pygame.K_f)
        fishing = self.app.states.current
        self.assertIsInstance(fishing, FishingState)
        fishing.session.rng.seed(2)
        for _ in range(2000):
            shake_input(self.app)
            self.app.states.update(1 / 60)
            if fishing.session.state == 'bite': break
        self.press(pygame.K_SPACE)
        for _ in range(10000):
            reel = fishing.session.reel
            held = reel.bar_y + reel.velocity * .2 > reel.fish_y
            with patch('pygame.key.get_pressed', return_value={pygame.K_SPACE: held}):
                self.app.states.update(1 / 120)
            if fishing.session.state in ('caught', 'escaped'): break
        self.assertEqual(fishing.session.state, 'caught')
        self.assertEqual(len(self.app.progress.inventory_fish), 30)
        self.assertEqual(len(self.app.saves.load().inventory_fish), 30)
        self.app.states.update(1.1)
        with patch.object(self.app.ui, 'label', wraps=self.app.ui.label) as labels:
            self.app.render()
        self.assertIn('New to bestiary!', [call.args[1] for call in labels.call_args_list])
        self.press(pygame.K_RETURN)
        before = copy.deepcopy(self.app.progress.to_dict())
        self.press(pygame.K_f)
        self.assertIs(self.app.states.current, self.shore)
        self.assertIn('Fish inventory full (30/30)', self.shore.notice)
        self.assertEqual(self.app.progress.to_dict(), before)

    def test_full_bag_blocks_regular_and_all_six_legendary_casts_without_spending_bait(self):
        for region, level in self.app.data.levels.items():
            p = prepared_progress(self.app.data, region)
            p.inventory_fish = [{'fish_id': 'sardine', 'weight_kg': .3} for _ in range(30)]
            boss = self.app.data.fish[level['boss_id']]
            p.equipped_bait, p.bait_quantities = boss['preferred_bait'], {boss['preferred_bait']: 2}
            before, rng = copy.deepcopy(p.to_dict()), random.Random(31)
            state = rng.getstate()
            with self.subTest(region=region), self.assertRaisesRegex(ValueError, 'Fish inventory full'):
                FishingSession(self.app.data, p, boss['spot_id'], 'night', rng)
            self.assertEqual(p.to_dict(), before)
            self.assertEqual(rng.getstate(), state)
        self.fill()
        with self.assertRaisesRegex(ValueError, 'Fish inventory full'):
            FishingSession(self.app.data, self.app.progress, 'harbor_pier', 'day')

    def test_selling_one_fish_restores_casting_and_preserves_discoveries(self):
        self.fill()
        discoveries = dict(self.app.progress.discoveries)
        self.app.states.push(EconomyState(self.app, 'sell'))
        self.press(pygame.K_RETURN)
        self.assertEqual(len(self.app.progress.inventory_fish), 29)
        self.assertGreater(self.app.progress.gold, 0)
        self.assertEqual(self.app.progress.discoveries, discoveries)
        self.assertEqual(len(self.app.saves.load().inventory_fish), 29)
        self.press(pygame.K_ESCAPE)
        self.press(pygame.K_f)
        self.assertIsInstance(self.app.states.current, FishingState)

    def test_failed_sale_does_not_free_capacity_or_change_gold_and_discoveries(self):
        self.fill()
        before = copy.deepcopy(self.app.progress.to_dict())
        with self.assertRaisesRegex(ValueError, 'could not be saved'):
            Economy(self.app.data, self.app.progress, lambda _: False).sell(0)
        self.assertEqual(self.app.progress.to_dict(), before)
        self.press(pygame.K_f)
        self.assertIs(self.app.states.current, self.shore)
        self.assertIn('Fish inventory full', self.shore.notice)

    def test_existing_oversized_saves_keep_every_fish_until_sold(self):
        self.fill(35)
        before = copy.deepcopy(self.app.progress.inventory_fish)
        self.assertTrue(self.app.saves.save(self.app.progress))
        restored = self.app.saves.load()
        self.assertEqual(restored.inventory_fish, before)
        with self.assertRaisesRegex(ValueError, r'35/30'):
            FishingSession(self.app.data, restored, 'harbor_pier', 'day')
        discoveries = dict(restored.discoveries)
        service = Economy(self.app.data, restored, self.app.saves.save)
        service.sell()
        self.assertEqual(restored.inventory_fish, [])
        self.assertEqual(restored.discoveries, discoveries)
        self.assertEqual(self.app.saves.load(), restored)
        self.assertEqual(FishingSession(self.app.data, restored, 'harbor_pier', 'day').state, 'casting')


if __name__ == '__main__':
    unittest.main()
