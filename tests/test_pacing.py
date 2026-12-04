"""Ready pauses, rarity/resilience balance and the catch-to-island input flow."""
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

from fih.fishing.reeling import Reeling, progress_gain, progress_speed_penalty, movement_factor, READY_SECONDS
from fih.bosses.encounter import Encounter
from fih.app import GameApp
from fih.core.assets import AssetManager
from fih.core.config import Config
from fih.core.data import GameData
from fih.screens.harbor import HarborState
from fih.screens.boss import BossState
from fih.screens.fishing import FishingState
from fih.screens.overlays import ControlsState, RegionUnlockedState
from tests.helpers.legendary_fixture import prepared_progress
from tests.helpers.fishing_pilot import shake_input


class ReelPacingTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = GameData(AssetManager())

    def test_one_second_ready_freezes_both_indicators_progress_and_rng(self):
        for held in (False, True):
            rng = random.Random(4)
            reel = Reeling(self.data.rods['wooden_rod'], self.data.fish['sardine'], rng=rng)
            before_rng = rng.getstate()
            for _ in range(4):
                reel.tick(.25, held)
                self.assertEqual((reel.fish_y, reel.bar_y, reel.velocity, reel.elapsed, reel.progress), (62, 62, 0, 0, 30))
                self.assertEqual(rng.getstate(), before_rng)
            self.assertEqual(reel.ready_remaining, 0)
            reel.tick(1 / 60, held)
            self.assertGreater(reel.elapsed, 0)
            self.assertNotEqual(reel.bar_y, 62)

    def test_every_boss_reel_and_long_frame_receive_the_ready_pause(self):
        for boss in self.data.bosses.values():
            e = Encounter(boss, rod=self.data.rods[boss['required_rod_id']])
            e.elapsed = e.duration
            e.tick(.01)
            self.assertEqual(e.reeling.fish['rarity'], 'legendary')
            self.assertEqual(progress_speed_penalty(e.reeling.fish), self.data.fish[boss['id']]['progress_speed_penalty_pct'])
            self.assertEqual(e.reeling.ready_remaining, READY_SECONDS)
            for _ in range(4): e.tick(.25, held=True)
            self.assertEqual((e.reeling.bar_y, e.reeling.fish_y, e.reeling.progress), (62, 62, 20))
            self.assertEqual(e.resistance, 100)
        e.reeling.ready_remaining = READY_SECONDS
        e.reeling.tick(100, True)
        self.assertEqual(e.reeling.ready_remaining, .75)

    def test_species_penalties_control_real_gain_independently_of_rarity(self):
        rod = dict(self.data.rods['wooden_rod'], resilience_pct=0)
        for source in self.data.fish.values():
            fish = dict(source, difficulty=1)
            penalty = source['progress_speed_penalty_pct']
            self.assertEqual(progress_speed_penalty(fish), penalty)
            self.assertAlmostEqual(progress_gain(fish) / 23.1, 1 - penalty / 100)
            self.assertEqual(progress_speed_penalty(dict(fish, rarity='common')), penalty)
            self.assertEqual(progress_speed_penalty(dict(fish, rarity='legendary')), penalty)
            reel = Reeling(rod, fish, ready_remaining=0, change_in=100, target_y=62)
            reel.tick(.05, False)
            self.assertAlmostEqual(reel.progress - 30, progress_gain(fish) * .05)
        self.assertEqual(progress_speed_penalty(self.data.fish['sardine']), 0)
        self.assertEqual(progress_speed_penalty(self.data.fish['coral_jellyfish']), 0)
        self.assertEqual(progress_speed_penalty(self.data.fish['silver_carp']), 15)
        self.assertEqual(progress_speed_penalty(self.data.fish['golden_koi']), 18)
        self.assertEqual(progress_speed_penalty({'rarity': 'legendary'}), 0)

    def test_invalid_species_penalties_and_mismatched_boss_profiles_are_rejected(self):
        for value in (None, -1, 91, True, 12.5):
            assets = AssetManager()
            fish = copy.deepcopy(assets.json('data/catalogs/fish.json'))
            fish[0]['progress_speed_penalty_pct'] = value
            original = assets.json
            with patch.object(assets, 'json', side_effect=lambda path: fish if path == 'data/catalogs/fish.json' else original(path)):
                with self.assertRaisesRegex(ValueError, 'progress-speed penalty'):
                    GameData(assets)
        assets = AssetManager()
        bosses = copy.deepcopy(assets.json('data/catalogs/bosses.json'))
        bosses[0]['progress_speed_penalty_pct'] += 1
        original = assets.json
        with patch.object(assets, 'json', side_effect=lambda path: bosses if path == 'data/catalogs/bosses.json' else original(path)):
            with self.assertRaisesRegex(ValueError, 'differs from its fish profile'):
                GameData(assets)

    def test_rare_fish_actually_turn_more_often_and_resilience_calms_them(self):
        turns_by_rod = []
        for resilience in (0, 75):
            turns = []
            for rarity in ('common', 'uncommon', 'rare', 'epic', 'legendary'):
                rod = dict(self.data.rods['wooden_rod'], resilience_pct=resilience)
                fish = dict(self.data.fish['mackerel'], rarity=rarity, resilience_pct=90)
                changes = 0
                for seed in range(6):
                    reel = Reeling(rod, fish, rng=random.Random(seed), ready_remaining=0)
                    for _ in range(7200):
                        before = reel.change_in
                        reel.tick(1 / 120, False)
                        changes += reel.change_in > before
                        reel.progress = 50  # Isolate fish motion from catch/escape transitions.
                turns.append(changes)
            self.assertTrue(all(a < b for a, b in zip(turns, turns[1:])))
            turns_by_rod.append(turns)
        self.assertTrue(all(low > high for low, high in zip(*turns_by_rod)))

    def test_resilience_reduces_real_fish_speed_and_direction_change_frequency(self):
        fish = dict(self.data.fish['phantom_shark'], movement_pattern='smooth')
        distances, intervals = [], []
        for resilience in (0, 45, 90):
            rod = dict(self.data.rods['abyssal_rod'], resilience_pct=resilience)
            reel = Reeling(rod, fish, ready_remaining=0, target_y=110, change_in=100)
            reel.tick(.1, False)
            distances.append(reel.fish_y - 62)
            reel.change_in = 0
            reel.rng.seed(7)
            reel.tick(.01, False)
            intervals.append(reel.change_in)
        self.assertTrue(distances[0] > distances[1] > distances[2] > 0)
        self.assertTrue(intervals[0] < intervals[1] < intervals[2])

    def test_turns_and_control_changes_ease_instead_of_instantly_reversing(self):
        reel = Reeling(self.data.rods['wooden_rod'], self.data.fish['sardine'],
                       ready_remaining=0, target_y=110, change_in=100)
        for _ in range(20): reel.tick(1 / 120, True)
        before_fish = reel.fish_velocity
        before_acceleration = reel.control_acceleration
        self.assertGreater(before_fish, 0)
        reel.target_y = 6
        reel.tick(1 / 120, False)
        self.assertTrue(0 < reel.fish_velocity < before_fish)
        self.assertTrue(before_acceleration < reel.control_acceleration < 410)
        for _ in range(30): reel.tick(1 / 120, False)
        self.assertLess(reel.fish_velocity, 0)

    def test_smoothed_motion_remains_consistent_at_different_frame_rates(self):
        outcomes = []
        for rate in (30, 60, 120, 240):
            reel = Reeling(self.data.rods['wooden_rod'], self.data.fish['sardine'],
                           ready_remaining=0, target_y=110, change_in=100)
            for frame in range(round(rate * .6)):
                reel.tick(1 / rate, frame < round(rate * .2))
            outcomes.append((reel.fish_y, reel.bar_y, reel.progress))
        for outcome in outcomes[1:]:
            self.assertAlmostEqual(outcome[0], outcomes[0][0], delta=.25)
            self.assertAlmostEqual(outcome[1], outcomes[0][1], delta=1)
            self.assertAlmostEqual(outcome[2], outcomes[0][2], delta=.5)


class PacingInputTests(unittest.TestCase):
    def setUp(self):
        self.directory = tempfile.TemporaryDirectory()
        self.app = GameApp(Config(window_size=(480, 270), audio_enabled=False,
                                  save_path=Path(self.directory.name) / 'progress.json'))
        self.app.progress = prepared_progress(self.app.data)
        self.app.progress.player_x = 732
        self.app.progress.equipped_bait = 'worm'
        self.app.progress.bait_quantities = {'worm': 5}
        self.app.states.reset(HarborState(self.app))
        pygame.event.clear()

    def tearDown(self):
        self.app.close()
        self.directory.cleanup()

    def press(self, key):
        self.app.handle_events([pygame.event.Event(pygame.KEYDOWN, key=key)])

    def click(self, rect):
        self.app.handle_events([pygame.event.Event(pygame.MOUSEBUTTONDOWN, button=1, pos=rect.center)])

    def hook_boss(self):
        self.press(pygame.K_f)
        fishing = self.app.states.current
        self.assertIsInstance(fishing, FishingState)
        fishing.session.rng.seed(31)
        for _ in range(1000):
            shake_input(self.app)
            self.app.states.update(1 / 60)
            if fishing.session.state == 'bite': break
        self.assertEqual(fishing.session.species['rarity'], 'legendary')
        self.press(pygame.K_SPACE)
        self.assertIsInstance(self.app.states.current, BossState)
        return self.app.states.current

    def capture_popup(self):
        boss = self.hook_boss()
        boss.encounter.state = 'captured'
        self.app.states.update(.01)
        self.app.states.update(2)
        self.press(pygame.K_RETURN)
        self.assertIsInstance(self.app.states.current, RegionUnlockedState)
        return self.app.states.current

    def test_vertical_penalty_is_crisp_cached_and_stays_beside_the_lane_at_edges(self):
        renderer = self.app.reeling_panel
        for fish in self.app.data.fish.values():
            reel = Reeling(self.app.data.rods['wooden_rod'], fish)
            label = renderer.penalty_label(reel)
            self.assertIs(label, renderer.penalty_label(reel))
            if progress_speed_penalty(fish) == 0:
                self.assertIsNone(label)
            else:
                self.assertGreater(label.get_height(), label.get_width())
                self.assertEqual(set(pygame.image.tobytes(label, 'RGBA')[3::4]), {0, 255})
            for x in (0, 220, 450):
                player = pygame.Rect(x, 144, 30, 32)
                for facing in (-1, 1):
                    surface = pygame.Surface((480, 270), pygame.SRCALPHA)
                    bounds = renderer.draw(surface, reel, player_rect=player, facing=facing)
                    self.assertEqual(bounds.width, 30 if label is None else 42)
                    self.assertEqual(bounds.height, 168)
                    self.assertTrue(pygame.Rect(0, 0, 480, 270).contains(bounds))
                    self.assertFalse(bounds.colliderect(player))
                    self.assertTrue(bounds.contains(surface.get_bounding_rect()))

    def test_meter_shows_net_progress_and_equipment_lists_the_rod_bonus(self):
        from fih.screens.economy import EconomyState
        from fih.screens.bag import BagState
        renderer=self.app.reeling_panel
        renderer.penalty_labels.clear()
        rod=self.app.data.rods['ancient_rod']
        fish=self.app.data.fish['abyssal_serpent']
        with patch.object(renderer,'penalty_font',wraps=renderer.penalty_font) as font:
            renderer.penalty_label(Reeling(rod,fish))
            self.assertEqual(font.render.call_args_list[0].args[0],'-50% progress speed')
            renderer.penalty_label(Reeling(rod,self.app.data.fish['sardine']))
            self.assertEqual(font.render.call_args_list[-1].args[0],'+15% progress speed')
        self.app.progress=prepared_progress(self.app.data,'level_05')
        shop=EconomyState(self.app,'rods')
        row=next(row for row in shop.rows if row['id']=='ancient_rod')
        self.assertIn('Progress speed: +15%',row['description'])
        if 'ancient_rod' not in self.app.progress.owned_rods:
            self.app.progress.owned_rods.append('ancient_rod')
        bag=BagState(self.app)
        row=next(row for row in bag.rows if row['id']=='ancient_rod')
        self.assertIn('Progress speed: +15%',row['description'])

    def test_losing_boss_returns_to_fishing_and_requires_a_fresh_hook_every_time(self):
        shore = self.app.states.current
        before = copy.deepcopy(self.app.progress.discoveries)
        for _ in range(4):
            boss = self.hook_boss()
            self.assertEqual(boss.encounter.resistance, 100)
            boss.encounter.line, boss.encounter.invulnerable = 1, 0
            boss.encounter.damage()
            self.app.states.update(.01)
            self.assertIs(self.app.states.current, shore)
            self.assertEqual(self.app.progress.discoveries, before)
            self.assertFalse(self.app.progress.captured_bosses)
            self.assertFalse(self.app.progress.inventory_fish)
            self.assertEqual(self.app.progress.gold, 0)
            self.press(pygame.K_r)
            self.assertIs(self.app.states.current, shore)
        self.assertEqual(self.app.saves.load().bait_quantities['worm'], 1)

    def test_unlock_popup_stay_preserves_saved_unlock_and_chart_travel_works_later(self):
        shore = self.app.states.current
        popup = self.capture_popup()
        self.assertEqual([item.label for item in popup.menu.items], ['Proceed', 'Stay here'])
        self.assertIn('New island unlocked: Banago Coast', popup.message)
        self.assertEqual(popup.content.max_offset, 0)
        self.assertFalse(popup.menu.rects[0].colliderect(popup.menu.rects[1]))
        self.assertLess(popup.content.rect.bottom, popup.menu.rects[0].top)
        loaded = self.app.saves.load()
        self.assertIn('level_02', loaded.unlocked_regions)
        self.assertEqual(loaded.discoveries['ancient_catfish'], 1)
        self.app.render()
        self.click(popup.menu.rects[1])
        self.assertIs(self.app.states.current, shore)
        self.assertEqual(self.app.progress.current_region, 'level_01')
        self.press(pygame.K_m)
        self.press(pygame.K_RIGHT)
        self.press(pygame.K_RETURN)
        self.assertEqual(self.app.progress.current_region, 'level_02')
        self.assertEqual(self.app.saves.load().discoveries['ancient_catfish'], 1)

    def test_unlock_popup_keyboard_proceed_travels_and_saves(self):
        popup = self.capture_popup()
        self.press(pygame.K_LEFT)
        self.press(pygame.K_RETURN)
        self.assertEqual(self.app.progress.current_region, 'level_02')
        self.assertIsInstance(self.app.states.current, HarborState)
        self.assertEqual(self.app.saves.load().current_region, 'level_02')

    def test_failed_travel_keeps_popup_unlock_and_rewards_without_duplicates(self):
        popup = self.capture_popup()
        before = copy.deepcopy(self.app.progress.to_dict())
        with patch.object(self.app.saves, 'save', return_value=False):
            self.click(popup.menu.rects[0])
        self.assertIs(self.app.states.current, popup)
        self.assertEqual(self.app.progress.to_dict(), before)
        self.assertIn('Travel could not be saved', '\n'.join(popup.content.lines))
        self.press(pygame.K_ESCAPE)
        self.assertIsInstance(self.app.states.current, HarborState)
        self.assertEqual(self.app.progress.discoveries['ancient_catfish'], 1)

    def test_unlock_popup_waits_for_successful_reward_save(self):
        boss = self.hook_boss()
        boss.progression.save = lambda _: False
        boss.encounter.state = 'captured'
        self.app.states.update(.01)
        self.assertIs(self.app.states.current, boss)
        self.assertNotIn('level_02', self.app.progress.unlocked_regions)
        boss.progression.save = self.app.saves.save
        self.press(pygame.K_RETURN)
        self.app.states.update(2)
        self.press(pygame.K_RETURN)
        self.assertIsInstance(self.app.states.current, RegionUnlockedState)
        self.assertEqual(self.app.progress.discoveries['ancient_catfish'], 1)

    def test_f1_freezes_regular_reel_ready_pause(self):
        shore = self.app.states.current
        shore.player.x = self.app.progress.player_x = 645
        self.press(pygame.K_f)
        fishing = self.app.states.current
        for _ in range(1000):
            shake_input(self.app)
            self.app.states.update(1 / 60)
            if fishing.session.state == 'bite': break
        self.press(pygame.K_SPACE)
        reel = fishing.session.reel
        self.assertEqual(reel.ready_remaining, READY_SECONDS)
        self.assertLessEqual(fishing.panel.ready_label.get_width(), 36)
        self.app.render()
        self.press(pygame.K_F1)
        self.assertIsInstance(self.app.states.current, ControlsState)
        self.app.states.update(2)
        self.assertEqual(reel.ready_remaining, READY_SECONDS)
        self.assertEqual((reel.fish_y, reel.bar_y, reel.progress), (62, 62, 30))
        self.press(pygame.K_F1)
        self.app.states.update(.1)
        self.assertAlmostEqual(reel.ready_remaining, .9)
