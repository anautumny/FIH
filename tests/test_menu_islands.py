"""Main/pause menu island entry points preserve locks, saves and active casts."""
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
from fih.screens.main_menu import MainMenuState
from fih.screens.character import CharacterSelectState
from fih.screens.harbor import HarborState
from fih.screens.sea_chart import SeaChartState
from fih.screens.overlays import PauseState
from tests.helpers.legendary_fixture import prepared_progress


class MenuIslandTests(unittest.TestCase):
    def setUp(self):
        self.directory = tempfile.TemporaryDirectory()
        self.path = Path(self.directory.name) / 'progress.json'
        self.app = GameApp(Config(window_size=(480, 270), audio_enabled=False, save_path=self.path))

    def tearDown(self):
        self.app.close()
        self.directory.cleanup()

    def press(self, key):
        self.app.handle_events([pygame.event.Event(pygame.KEYDOWN, key=key), pygame.event.Event(pygame.KEYUP, key=key)])

    def choose(self, label):
        menu = self.app.states.current.menu
        menu.selected = next(i for i, item in enumerate(menu.items) if item.label == label)
        self.press(pygame.K_RETURN)

    def saved_menu(self, region='level_02'):
        p = prepared_progress(self.app.data, region)
        p.character, p.gold, p.player_x = 'girl', 432, 200
        self.assertTrue(self.app.saves.save(p))
        self.app.states.reset(MainMenuState(self.app))
        return p

    def test_first_play_can_preview_cancel_or_select_balaring_without_creating_a_save_early(self):
        self.choose('Islands')
        chart = self.app.states.current
        self.assertIsInstance(chart, SeaChartState)
        self.assertIsNone(self.app.progress)
        self.assertFalse(self.path.exists())
        chart.draw(self.app.canvas)
        island_labels = [chart.island_label(i) for i in range(6)]
        self.assertEqual(island_labels, ['Balaring Harbor'] + ['???'] * 5)
        self.press(pygame.K_RIGHT)
        self.press(pygame.K_RETURN)
        self.assertIs(self.app.states.current, chart)
        self.assertIn('Locked', chart.notice)
        self.press(pygame.K_ESCAPE)
        self.assertIsInstance(self.app.states.current, MainMenuState)
        self.assertNotIn('Continue', [item.label for item in self.app.states.current.menu.items])
        self.choose('Islands')
        self.press(pygame.K_RETURN)
        self.assertIsInstance(self.app.states.current, CharacterSelectState)
        self.assertFalse(self.path.exists())
        self.press(pygame.K_RETURN)
        self.assertIsInstance(self.app.states.current, HarborState)
        self.assertEqual(self.app.saves.load().current_region, 'level_01')
        self.assertEqual(len(self.app.states.stack), 1)

    def test_saved_current_island_resumes_the_same_position_without_replacing_save(self):
        p = self.saved_menu()
        before = self.path.read_bytes()
        self.choose('Islands')
        chart = self.app.states.current
        marker = chart.marker_rect.copy()
        chart.selected = 0
        chart.draw(self.app.canvas)
        self.assertEqual(chart.marker_rect, marker)
        self.assertEqual(chart.current_index, 1)
        self.assertEqual(marker.midbottom, chart.rects[1].center)
        self.assertEqual(pygame.image.tobytes(chart.marker_frames[0], 'RGBA'),
                         pygame.image.tobytes(self.app.assets.image('assets/characters/girl/idle/00.png'), 'RGBA'))
        chart.selected = 1
        self.press(pygame.K_RETURN)
        self.assertIsInstance(self.app.states.current, HarborState)
        self.assertEqual(self.app.progress.to_dict(), p.to_dict())
        self.assertEqual(self.app.states.current.player.x, 200)
        self.assertEqual(self.path.read_bytes(), before)
        self.assertEqual(len(self.app.states.stack), 1)

    def test_saved_unlocked_island_travel_keeps_character_gear_gold_and_collection(self):
        p = self.saved_menu()
        self.choose('Islands')
        chart = self.app.states.current
        chart.selected = 0
        self.press(pygame.K_RETURN)
        restored = self.app.saves.load()
        self.assertEqual(restored.current_region, 'level_01')
        for field in ('character', 'gold', 'owned_rods', 'equipped_rod', 'discoveries', 'completed_regions', 'unlocked_regions'):
            self.assertEqual(getattr(restored, field), getattr(p, field))
        self.assertEqual(len(self.app.states.stack), 1)
        self.assertIsInstance(self.app.states.current, HarborState)

    def test_failed_menu_travel_retains_original_save_and_readonly_preview(self):
        p = self.saved_menu()
        self.choose('Islands')
        chart = self.app.states.current
        before, original = self.path.read_bytes(), copy.deepcopy(chart.progress.to_dict())
        chart.selected = 0
        with patch.object(self.app.saves, 'save', return_value=False): self.press(pygame.K_RETURN)
        self.assertIs(self.app.states.current, chart)
        self.assertIsNone(self.app.progress)
        self.assertEqual(chart.progress.to_dict(), original)
        self.assertEqual(self.path.read_bytes(), before)
        self.assertIn('could not be saved', chart.notice)
        self.assertEqual(self.app.saves.load(), p)

    def test_menu_cannot_bypass_final_island_equipment_requirement(self):
        p = prepared_progress(self.app.data, 'final_boss')
        p.current_region, p.equipped_rod = 'level_05', 'wooden_rod'
        self.assertTrue(self.app.saves.save(p))
        self.app.states.reset(MainMenuState(self.app))
        self.choose('Islands')
        chart = self.app.states.current
        chart.selected = 5
        self.press(pygame.K_RETURN)
        self.assertIs(self.app.states.current, chart)
        self.assertIsNone(self.app.progress)
        self.assertIn('Equip the Abyssal Rod', chart.notice)
        self.assertEqual(self.app.saves.load(), p)

    def test_pause_menu_islands_resume_exploration_and_are_disabled_during_a_cast(self):
        self.saved_menu('level_01')
        self.choose('Continue')
        self.app.states.current.player.x = self.app.progress.player_x = 645
        self.press(pygame.K_ESCAPE)
        pause = self.app.states.current
        self.assertIsInstance(pause, PauseState)
        for rect in pause.menu.rects:
            self.assertTrue(pygame.Rect(124, 28, 232, 226).contains(rect))
        self.choose('Islands')
        self.assertIsInstance(self.app.states.current, SeaChartState)
        self.press(pygame.K_RETURN)
        self.assertIsInstance(self.app.states.current, HarborState)
        self.assertEqual(len(self.app.states.stack), 1)
        self.press(pygame.K_f)
        fishing = self.app.states.current
        self.press(pygame.K_ESCAPE)
        pause = self.app.states.current
        island_item = next(item for item in pause.menu.items if item.label == 'Islands')
        self.assertFalse(island_item.enabled)
        self.choose('Islands')
        self.assertIs(self.app.states.current, pause)
        self.press(pygame.K_ESCAPE)
        self.assertIs(self.app.states.current, fishing)


if __name__ == '__main__':
    unittest.main()
