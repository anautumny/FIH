"""Upgraded rods work for hooks, rewards and rematches without skipping locks."""
import os
from pathlib import Path
import random
import tempfile
import unittest

os.environ['SDL_VIDEODRIVER'] = 'dummy'
os.environ['SDL_AUDIODRIVER'] = 'dummy'
os.environ['PYGAME_HIDE_SUPPORT_PROMPT'] = '1'
from fih.app import GameApp
from fih.core.config import Config
from fih.fishing.rules import boss_rod_ready
from fih.fishing.session import FishingSession
from fih.gameplay.progression import Progression
from fih.screens.abyss import AbyssState
from fih.screens.boss import BossState
from fih.screens.index import FishIndexState
from tests.helpers.fishing_pilot import shake_session_input
from tests.helpers.legendary_fixture import prepared_progress


class BossRodTests(unittest.TestCase):
    def setUp(self):
        self.directory = tempfile.TemporaryDirectory()
        self.app = GameApp(Config(audio_enabled=False, window_size=(480, 270),
                                 save_path=Path(self.directory.name)/'progress.json'))

    def tearDown(self):
        self.app.close()
        self.directory.cleanup()

    def test_all_bosses_accept_every_owned_rod_with_sufficient_capacity(self):
        for region, level in self.app.data.levels.items():
            p = self.app.progress = prepared_progress(self.app.data, region)
            rules = Progression(self.app.data, p, lambda _: True)
            boss = self.app.data.fish[level['boss_id']]
            for rod in self.app.data.rods.values():
                if rod['id'] not in p.owned_rods:
                    p.owned_rods.append(rod['id'])
                p.equipped_rod = rod['id']
                self.assertEqual(rules.boss_ready(boss['id'], boss['spot_id'], 'day'),
                                 rod['max_kg'] >= boss['weight_max_kg'], (boss['id'], rod['id']))
                self.assertFalse(rules.boss_ready(boss['id'], 'wrong_spot', 'day'))
            p.equipped_rod = None
            self.assertFalse(rules.boss_ready(boss['id'], boss['spot_id'], 'day'))
            self.assertFalse(boss_rod_ready(boss, None))

    def test_upgraded_rod_can_hook_boss_and_repeat_capture_with_one_reward(self):
        p = self.app.progress = prepared_progress(self.app.data)
        p.owned_rods.append('reef_rod')
        p.equipped_rod = 'reef_rod'
        session = FishingSession(self.app.data, p, 'legendary_pier', 'day', random.Random(31))
        session.tick(.4, False, 'day')
        for _ in range(2000):
            shake_session_input(session)
            session.tick(1/60, False, 'day')
            if session.state != 'shaking':
                break
        self.assertEqual(session.species['id'], 'ancient_catfish')
        self.assertTrue(session.hook())
        rules = Progression(self.app.data, p, self.app.saves.save)
        rules.capture_boss('ancient_catfish', repeat=True)
        gold = p.gold
        rules.capture_boss('ancient_catfish', repeat=True)
        saved = self.app.saves.load()
        self.assertEqual(saved.gold, gold)
        self.assertEqual(saved.inventory_fish[0]['quantity'], 2)
        self.assertEqual(saved.equipped_rod, 'reef_rod')
        self.app.states.reset(AbyssState(self.app))
        self.assertIn('or stronger', next(row['description'] for row in FishIndexState(self.app).rows
                                       if row['id'] == 'ancient_catfish'))

    def test_leviathan_rematches_keep_the_equipped_rod_and_its_stats(self):
        self.app.progress = prepared_progress(self.app.data)
        self.app.apply_cheat('BALIKPASSION')
        for code in ('BOSSBALARING', 'BOSSABYSS'):
            self.app.apply_cheat(code)
            fight = self.app.states.current
            self.assertIsInstance(fight, BossState)
            self.assertEqual(self.app.progress.equipped_rod, 'leviathan_rod')
            self.assertIs(fight.encounter.rod, self.app.data.rods['leviathan_rod'])
            fight.encounter.state = 'captured'
            fight.award()
            self.assertTrue(fight.rewarded, fight.notice)

    def test_final_rod_capacity_does_not_unlock_an_unearned_island(self):
        self.app.progress = prepared_progress(self.app.data)
        with self.assertRaisesRegex(ValueError, 'locked'):
            self.app.travel('final_boss')
        p = self.app.progress = prepared_progress(self.app.data, 'final_boss')
        p.current_region = 'level_05'
        p.equipped_rod = 'ancient_rod'
        p.owned_rods.append('ancient_rod')
        with self.assertRaisesRegex(ValueError, 'stronger rod'):
            self.app.travel('final_boss')
        p.equipped_rod = 'abyssal_rod'
        self.app.travel('final_boss')
        self.assertIsInstance(self.app.states.current, AbyssState)
