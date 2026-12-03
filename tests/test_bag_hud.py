"""Owned equipment, no-rod casting, compact HUD details and save compatibility."""
import copy
import os
from pathlib import Path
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
from fih.gameplay.progression import Progression
from fih.core.save import Progress
from fih.world.clock import WorldClock, weather_for_slot
from fih.screens.harbor import HarborState
from fih.screens.bag import BagState
from fih.screens.overlays import PauseState
from tests.helpers.fishing_pilot import shake_input
from fih.fishing.reeling import Reeling, TRACK_HEIGHT


class BagHudTests(unittest.TestCase):
    def setUp(self):
        self.directory = tempfile.TemporaryDirectory()
        self.app = GameApp(Config(window_size=(480, 270), audio_enabled=False,
                                  save_path=Path(self.directory.name) / 'progress.json'))
        self.app.progress = Progress(player_x=645, owned_rods=['wooden_rod', 'copper_rod'],
            bait_quantities={'worm': 3, 'shrimp': 2, 'bread': 0},
            inventory_fish=[{'fish_id': 'sardine', 'weight_kg': .3}], weather_seed=123)
        self.app.states.reset(HarborState(self.app))
        self.shore = self.app.states.current
        pygame.event.clear()

    def tearDown(self):
        self.app.close()
        self.directory.cleanup()

    def press(self, key):
        self.app.handle_events([pygame.event.Event(pygame.KEYDOWN, key=key)])

    def click(self, rect):
        self.app.handle_events([pygame.event.Event(pygame.MOUSEBUTTONDOWN, button=1, pos=rect.center)])

    def test_bag_equips_owned_rod_and_bait_and_the_actual_cast_uses_both(self):
        self.press(pygame.K_i)
        bag = self.app.states.current
        self.assertIsInstance(bag, BagState)
        self.press(pygame.K_DOWN)
        self.press(pygame.K_RETURN)
        self.assertEqual(self.app.progress.equipped_rod, 'copper_rod')
        self.press(pygame.K_TAB)
        self.assertEqual([row['id'] for row in bag.rows], ['worm', 'shrimp'])
        self.press(pygame.K_DOWN)
        self.press(pygame.K_RETURN)
        self.assertEqual(self.app.progress.equipped_bait, 'shrimp')
        self.press(pygame.K_i)
        self.assertEqual(self.shore.hotbar[0][1], 'copper_rod')
        saved = self.app.saves.load()
        self.assertEqual((saved.equipped_rod, saved.equipped_bait), ('copper_rod', 'shrimp'))
        self.press(pygame.K_f)
        fishing = self.app.states.current
        self.assertEqual(fishing.session.rod['id'], 'copper_rod')
        self.assertEqual(fishing.session.bait['id'], 'shrimp')
        self.assertIs(fishing.rod_visual,self.app.assets.rod_visual(self.app.data.rods['copper_rod']))

    def test_legacy_unequipped_rod_blocks_casting_until_equipped_again(self):
        self.app.progress.equipped_rod = None
        self.assertTrue(self.app.saves.save(self.app.progress))
        self.shore.refresh_hotbar()
        self.press(pygame.K_i)
        bag = self.app.states.current
        self.assertNotIn('Put away', [item[1] for item in bag.action_buttons()])
        self.assertIsNone(self.app.progress.equipped_rod)
        self.assertIsNone(self.app.saves.load().equipped_rod)
        self.press(pygame.K_i)
        self.assertEqual(self.shore.selected_slot, -1)
        self.assertIsNone(self.shore.hotbar[0])
        self.assertEqual([item[0] for item in self.shore.hotbar[1:]], ['bag', 'index', 'fish'])
        before = copy.deepcopy(self.app.progress.to_dict())
        self.press(pygame.K_f)
        self.assertIs(self.app.states.current, self.shore)
        self.assertIn('Equip a rod', self.shore.notice)
        self.assertEqual(self.app.progress.to_dict(), before)
        with self.assertRaisesRegex(ValueError, 'Equip a rod'):
            FishingSession(self.app.data, self.app.progress, 'harbor_pier', 'day')
        self.assertFalse(Progression(self.app.data, self.app.progress, self.app.saves.save).boss_ready('ancient_catfish', 'legendary_pier', 'day'))
        self.click(self.shore.hotbar_slot_rect(0))
        self.assertIsNone(self.app.progress.equipped_rod)
        self.assertEqual(self.shore.selected_slot, -1)
        self.press(pygame.K_i)
        self.press(pygame.K_RETURN)
        self.press(pygame.K_i)
        self.assertEqual(self.app.progress.equipped_rod, 'wooden_rod')
        self.assertEqual([item[1] for item in self.shore.hotbar if item and item[0] == 'rod'], ['wooden_rod'])
        self.press(pygame.K_f)
        self.assertEqual(self.app.states.current.session.state, 'casting')

    def test_active_bait_text_fits_above_inventory_and_hides_when_unequipped(self):
        p = self.app.progress
        self.assertEqual(self.shore.bait_label, '')
        self.assertLess(self.app.ui.bait.get_height(), self.app.ui.prompt.get_height())
        for bait in self.app.data.baits.values():
            p.equipped_bait = bait['id']
            p.bait_quantities[bait['id']] = 12345
            self.assertEqual(self.shore.bait_label, f"Bait: {bait['name']} x12345")
            rect = self.shore.bait_label_rect
            self.assertLess(rect.bottom, self.shore.inventory_rect.top)
            self.assertLessEqual(self.shore.inventory_rect.top - rect.bottom, 2)
            self.assertLessEqual(self.shore.HOTBAR_RECT.top - self.shore.inventory_rect.bottom, 2)
            self.assertGreater(rect.top, 205)
            self.assertLess(rect.bottom, self.shore.HOTBAR_RECT.top)
            self.assertGreaterEqual(rect.left, self.shore.HOTBAR_RECT.left)
            self.assertLessEqual(rect.right, self.shore.HOTBAR_RECT.right)
            self.assertFalse(rect.colliderect(self.shore.BAIT_NOTICE_RECT))
            self.assertLessEqual(self.app.ui.micro.size(f"Out of {bait['name']}!")[0], self.shore.BAIT_NOTICE_RECT.width - 16)
            with patch.object(self.app.ui, 'outlined_label', wraps=self.app.ui.outlined_label) as labels:
                self.app.render()
            self.assertIn(self.shore.bait_label, [call.args[1] for call in labels.call_args_list])
            bait_calls = [call for call in labels.call_args_list if call.args[1] == self.shore.bait_label]
            self.assertTrue(all(call.kwargs['font'] is self.app.ui.bait for call in bait_calls))
        p.equipped_bait = None
        self.assertEqual(self.shore.bait_label, '')
        self.assertEqual(self.shore.bait_label_rect.size, (0, 0))
        with patch.object(self.app.ui, 'outlined_label', wraps=self.app.ui.outlined_label) as labels:
            self.app.render()
        self.assertFalse(any(call.args[1].startswith('Bait:') for call in labels.call_args_list))

    def test_last_bait_bite_shows_once_without_interrupting_hook_reel_or_pause(self):
        p = self.app.progress
        p.equipped_bait, p.bait_quantities['worm'] = 'worm', 1
        self.press(pygame.K_f)
        fishing = self.app.states.current
        fishing.session.rng.seed(2)
        with patch.object(self.shore, 'notify_bait_depleted', wraps=self.shore.notify_bait_depleted) as notify:
            for _ in range(2000):
                shake_input(self.app)
                self.app.states.update(1 / 60)
                if fishing.session.state == 'bite': break
            self.assertEqual(fishing.session.state, 'bite')
            notify.assert_called_once_with('Worm')
            self.assertEqual(self.shore.bait_notice, 'Out of Worm!')
            self.assertEqual(self.shore.bait_notice_time, 4)
            self.assertEqual(self.shore.bait_label, '')
            self.assertLess(self.shore.BAIT_NOTICE_RECT.width * self.shore.BAIT_NOTICE_RECT.height, 132 * 34 * .6)
            self.assertIsNone(p.equipped_bait)  # Other owned bait is not silently equipped.
            self.assertEqual(p.bait_quantities['shrimp'], 2)
            saved = self.app.saves.load()
            self.assertEqual(saved.bait_quantities['worm'], 0)
            self.assertIsNone(saved.equipped_bait)
            self.app.render()
            self.press(pygame.K_SPACE)
            self.assertEqual(fishing.session.state, 'reeling')
            self.assertEqual(fishing.session.reel.ready_remaining, 1)
            self.press(pygame.K_ESCAPE)
            self.app.states.update(1)
            self.assertEqual(self.shore.bait_notice_time, 4)
            self.press(pygame.K_ESCAPE)
            self.assertIs(self.app.states.current, fishing)
            self.app.states.update(.1)
            self.assertAlmostEqual(self.shore.bait_notice_time, 3.9)
            self.app.states.update(4)
            self.assertEqual(self.shore.bait_notice_time, 0)
            notify.assert_called_once()

    def test_no_bait_remaining_bait_and_empty_retrieval_do_not_show_depletion(self):
        for bait, count, retrieve in ((None, 0, False), ('worm', 2, False), ('worm', 1, True)):
            with self.subTest(bait=bait, count=count, retrieve=retrieve):
                p = self.app.progress
                p.equipped_bait, p.bait_quantities['worm'] = bait, count
                self.app.states.reset(HarborState(self.app))
                shore = self.app.states.current
                self.press(pygame.K_f)
                fishing = self.app.states.current
                fishing.session.rng.seed(2)
                if retrieve:
                    self.press(pygame.K_f)
                    self.app.states.update(.4)
                    self.assertIs(self.app.states.current, shore)
                    self.assertEqual(p.bait_quantities['worm'], 1)
                else:
                    for _ in range(2000):
                        shake_input(self.app)
                        self.app.states.update(1 / 60)
                        if fishing.session.state == 'bite': break
                    self.assertEqual(fishing.session.state, 'bite')
                    self.assertEqual(p.bait_quantities['worm'], max(0, count - 1))
                self.assertEqual(shore.bait_notice_time, 0)
                self.assertEqual(shore.bait_notice, '')

    def test_equipment_save_failure_rolls_back_without_charging_or_changing_rod(self):
        self.press(pygame.K_i)
        bag = self.app.states.current
        self.press(pygame.K_DOWN)
        before = self.app.progress.to_dict()
        with patch.object(bag.service, 'save', return_value=False):
            self.click(bag.action_buttons()[0][0])
        self.assertEqual(self.app.progress.to_dict(), before)
        self.assertIn('could not be saved', bag.notice)

    def test_bag_tabs_show_only_owned_items_and_have_non_overlapping_actions(self):
        self.press(pygame.K_i)
        bag = self.app.states.current
        self.assertTrue(any('Resilience:' in line for line in bag.description.lines[:bag.description.visible_rows]))
        for index, tab in enumerate(bag.TABS):
            self.click(bag.tab_rects[index])
            self.assertEqual(bag.tab, tab)
            for rect, label, action, enabled in bag.action_buttons():
                self.assertFalse(rect.colliderect(bag.detail_rect))
                self.assertTrue(all(not rect.colliderect(tab_rect) for tab_rect in bag.tab_rects))
                self.assertLessEqual(self.app.ui.body.size(label)[0], rect.width - 12)
            self.app.render()
        self.assertEqual(bag.TABS, ('rods', 'bait'))
        self.assertTrue(all(row['kind'] == 'bait' for row in bag.rows))
        self.press(pygame.K_TAB)
        self.assertEqual(bag.tab, 'rods')
        self.press(pygame.K_TAB)
        self.assertEqual(bag.tab, 'bait')
        bag.switch_tab('bait')
        self.assertNotIn('bread', [row['id'] for row in bag.rows])
        with self.assertRaises(ValueError): bag.service.equip_bait('squid')
        self.assertTrue(all('Buy' not in action[1] for action in bag.action_buttons()))

    def test_default_hud_hides_weather_words_and_has_no_gold_background(self):
        surface = pygame.Surface((480, 270), pygame.SRCALPHA)
        with patch.object(self.app.ui, 'label', wraps=self.app.ui.label) as labels:
            self.shore.draw_status_hud(surface)
        shown = [call.args[1] for call in labels.call_args_list]
        self.assertFalse(any('/28' in label for label in shown))
        self.assertNotIn(self.shore.time.weather.title(), shown)
        self.assertEqual(surface.get_at((334, 8)).a, 0)
        self.assertEqual(surface.get_at((472, 46)).a, 0)
        self.assertEqual(self.shore.MENU_RECT.centerx, 240)
        self.assertFalse(self.shore.WEATHER_ICON_RECT.colliderect(self.shore.TIME_ICON_RECT))
        self.assertFalse(self.shore.TIME_ICON_RECT.colliderect(self.shore.HOTBAR_RECT))
        self.assertFalse(self.shore.SEASON_ICON_RECT.colliderect(self.shore.HOTBAR_RECT))
        self.assertFalse(self.shore.SEASON_ICON_RECT.colliderect(self.shore.WEATHER_ICON_RECT))
        icons = (self.shore.SEASON_ICON_RECT, self.shore.WEATHER_ICON_RECT, self.shore.TIME_ICON_RECT)
        self.assertLessEqual(icons[0].unionall(icons[1:]).width, 60)
        self.assertTrue(all(pygame.Rect(0, 0, 480, 270).contains(rect) for rect in icons))

    def test_hover_and_h_cycle_live_time_and_random_weather_details(self):
        with patch('pygame.mouse.get_pos', return_value=self.shore.TIME_ICON_RECT.center), \
             patch.object(self.app.ui, 'label', wraps=self.app.ui.label) as labels:
            self.app.render()
        self.assertTrue(any('08:00' in call.args[1] for call in labels.call_args_list))
        self.press(pygame.K_h)
        self.assertEqual(self.shore.status_detail, 1)
        self.press(pygame.K_h)
        self.assertEqual(self.shore.status_detail, 2)
        with patch('pygame.mouse.get_pos', return_value=(0, 0)), \
             patch.object(self.app.ui, 'label', wraps=self.app.ui.label) as labels:
            self.app.render()
        shown = [call.args[1] for call in labels.call_args_list]
        self.assertIn(self.shore.time.weather_label, shown)
        self.assertTrue(any('Next update' in label for label in shown))
        self.assertFalse(any('/28' in label for label in shown))
        remaining = self.shore.time.weather_seconds_remaining
        self.shore.time.advance(1)
        self.assertAlmostEqual(self.shore.time.weather_seconds_remaining, remaining - 1)
        self.press(pygame.K_h)
        self.assertEqual(self.shore.status_detail, 3)
        with patch('pygame.mouse.get_pos', return_value=(0, 0)), \
             patch.object(self.app.ui, 'label', wraps=self.app.ui.label) as labels:
            self.app.render()
        self.assertIn('Spring', [call.args[1] for call in labels.call_args_list])
        self.press(pygame.K_h)
        self.assertEqual(self.shore.status_detail, 0)
        self.click(self.shore.SEASON_ICON_RECT)
        self.assertEqual(self.shore.status_detail, 3)
        self.click(self.shore.SEASON_ICON_RECT)
        self.assertEqual(self.shore.status_detail, 0)
        self.app.progress.day = 6
        with patch('pygame.mouse.get_pos', return_value=self.shore.SEASON_ICON_RECT.center), \
             patch.object(self.app.ui, 'label', wraps=self.app.ui.label) as labels:
            self.app.render()
        shown = [call.args[1] for call in labels.call_args_list]
        self.assertIn('Summer', shown)
        self.assertIn('Next: Autumn', shown)
        self.assertFalse(any('/28' in label for label in shown))
        self.app.progress.current_region = 'final_boss'
        with patch('pygame.mouse.get_pos', return_value=self.shore.SEASON_ICON_RECT.center), \
             patch.object(self.app.ui, 'label', wraps=self.app.ui.label) as labels:
            self.app.render()
        self.assertIn('Summer', [call.args[1] for call in labels.call_args_list])

    def test_center_menu_opens_pause_and_pauses_the_world(self):
        self.click(self.shore.MENU_RECT)
        self.assertIsInstance(self.app.states.current, PauseState)
        before = self.app.progress.to_dict()
        self.app.states.update(5)
        self.assertEqual(self.app.progress.to_dict(), before)
        self.press(pygame.K_ESCAPE)
        self.assertIs(self.app.states.current, self.shore)

    def test_shake_counter_is_hidden_and_details_clear_the_reel(self):
        self.press(pygame.K_f)
        fishing = self.app.states.current
        self.app.states.update(.4)
        with patch('pygame.mouse.get_pos', return_value=(0, 0)), \
             patch.object(self.app.ui, 'outlined_label', wraps=self.app.ui.outlined_label) as labels:
            self.app.render()
        shown = [call.args[1] for call in labels.call_args_list]
        self.assertIn('Shake', shown)
        self.assertFalse(any(label.startswith('Shake ') for label in shown))
        for _ in range(2000):
            shake_input(self.app)
            self.app.states.update(1 / 60)
            if fishing.session.state == 'bite': break
        self.press(pygame.K_SPACE)
        meter = fishing.panel.draw(self.app.canvas, fishing.session.reel, fishing.fish_image,
                                   self.shore.player.screen_rect(self.shore.camera), self.shore.player.facing)
        self.assertFalse(meter.colliderect(self.shore.status_tip_rect(meter)))
        self.press(pygame.K_h)
        self.app.render()
        self.assertIs(self.app.states.current, fishing)

    def test_old_saves_load_and_random_weather_seed_survives_reload(self):
        document = self.app.progress.to_dict()
        document.pop('weather_seed')
        legacy = Progress.from_dict(document, self.app.data)
        self.assertEqual(legacy.weather_seed, 0)
        self.assertTrue(self.app.saves.save(self.app.progress))
        loaded = self.app.saves.load()
        self.assertEqual(loaded.weather_seed, 123)
        self.assertEqual(WorldClock(loaded).weather, self.shore.time.weather)
        first = [weather_for_slot(slot, 'level_01', 123) for slot in range(20)]
        other = [weather_for_slot(slot, 'level_01', 456) for slot in range(20)]
        self.assertNotEqual(first, other)
        for seed in (-1, True, 2**31):
            bad = self.app.progress.to_dict()
            bad['weather_seed'] = seed
            with self.assertRaises(ValueError): Progress.from_dict(bad, self.app.data)

    def test_reel_brakes_gently_at_both_track_ends(self):
        rod, fish = self.app.data.rods['wooden_rod'], self.app.data.fish['sardine']
        for direction in (-1, 1):
            reel = Reeling(rod, fish, ready_remaining=0, change_in=100)
            half = reel.bar_height / 2
            reel.bar_y = half + 1 if direction < 0 else TRACK_HEIGHT - half - 1
            reel.velocity = direction * 140
            reel.tick(1 / 120, direction < 0)
            self.assertLess(abs(reel.velocity), 60)
            self.assertTrue(half <= reel.bar_y <= TRACK_HEIGHT - half)
