"""Index island discovery gates, scope navigation and compact layout."""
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
from fih.core.save import Progress
from fih.screens.harbor import HarborState
from fih.screens.index import FishIndexState


class IndexIslandTests(unittest.TestCase):
    def setUp(self):
        self.directory = tempfile.TemporaryDirectory()
        self.app = GameApp(Config(window_size=(480, 270), audio_enabled=False,
            save_path=Path(self.directory.name) / 'progress.json'))
        self.app.progress = Progress(discoveries={'sardine': 2})
        self.app.states.reset(HarborState(self.app))
        self.index = FishIndexState(self.app)
        self.app.states.push(self.index)

    def tearDown(self):
        self.app.close()
        self.directory.cleanup()

    def press(self, key):
        self.app.handle_events([pygame.event.Event(pygame.KEYDOWN, key=key)])

    def click(self, rect):
        self.app.handle_events([pygame.event.Event(pygame.MOUSEBUTTONDOWN, button=1, pos=rect.center)])

    def test_current_index_keeps_discoveries_and_hints(self):
        index = self.index
        self.assertEqual(index.scope, 'current')
        self.assertFalse(index.island_list)
        self.assertEqual(len(index.rows), len(self.app.data.regional_fish('level_01')))
        self.assertEqual(index.rows[0]['name'], self.app.data.fish['sardine']['name'])
        self.assertIn('Catches: 2', index.rows[0]['description'])
        self.assertIn('Preferred bait:', index.rows[0]['description'])
        self.assertTrue(index.rows[-1]['description'].startswith('Clue\n'))
        self.assertNotIn('Preferred bait:', index.rows[-1]['description'])

    def test_locked_islands_hide_names_fish_art_and_hints_and_cannot_open(self):
        index, data = self.index, self.app.data
        with patch.object(data, 'regional_fish', wraps=data.regional_fish) as fish_query:
            self.press(pygame.K_TAB)
            self.assertTrue(index.island_list)
            self.assertEqual(len(index.rows), len(data.levels))
            for position in range(1, len(index.rows)):
                row = index.rows[position]
                self.assertEqual(row['name'], '???')
                self.assertEqual(row['status'], 'Locked')
                self.assertTrue(row['locked'])
                self.assertEqual(row['description'], index.rows[1]['description'])
                self.assertNotIn(data.levels[row['id']]['name'], row['description'])
                index.selected = position
                index.refresh_description()
                self.assertFalse(index.action_buttons()[0][-1])
                self.press(pygame.K_RETURN)
                self.click(index.action_buttons()[0][0])
                self.assertTrue(index.island_list)
                self.assertEqual(index.region, 'level_01')
            self.assertEqual([call.args[0] for call in fish_query.call_args_list], ['level_01'])
        self.press(pygame.K_TAB)
        self.assertEqual(index.scope, 'current')
        self.assertEqual(len(index.rows), len(self.app.data.regional_fish('level_01')))

    def test_unlocked_island_opens_without_travel_or_changes_to_progress(self):
        p, index = self.app.progress, self.index
        p.unlocked_regions.append('level_02')
        before = copy.deepcopy(p.to_dict())
        self.click(index.scope_rects[1])
        self.assertEqual(index.rows[1]['name'], self.app.data.levels['level_02']['name'])
        self.assertEqual(index.rows[2]['name'], '???')
        self.press(pygame.K_DOWN)
        self.click(index.action_buttons()[0][0])
        self.assertFalse(index.island_list)
        self.assertEqual(index.region, 'level_02')
        self.assertEqual({self.app.data.fish[row['id']]['level_id'] for row in index.rows}, {'level_02'})
        self.press(pygame.K_ESCAPE)
        self.assertTrue(index.island_list)
        self.assertEqual(index.selected, 1)
        self.click(index.scope_rects[0])
        self.assertEqual(index.region, p.current_region)
        self.assertEqual(p.to_dict(), before)
        self.press(pygame.K_b)
        self.assertIsInstance(self.app.states.current, HarborState)

    def test_locked_region_guard_never_constructs_a_fish_index(self):
        self.index.region = 'final_boss'
        with patch.object(self.app.data, 'regional_fish', wraps=self.app.data.regional_fish) as query:
            self.index.rebuild()
            self.assertEqual([call.args[0] for call in query.call_args_list], ['level_01'])
        self.assertTrue(self.index.island_list)
        self.assertTrue(all(row['kind'] == 'island' for row in self.index.rows))

    def test_every_unlocked_index_and_island_list_fit_the_existing_panel(self):
        index = self.index
        self.app.progress.unlocked_regions = list(self.app.data.levels)
        for region in self.app.data.levels:
            index.scope, index.island_list, index.region = 'all', False, region
            index.selected = 0
            index.rebuild()
            self.check_layout()
            index.show_islands()
            self.check_layout()

    def check_layout(self):
        index, ui = self.index, self.app.ui
        for rect in index.scope_rects:
            self.assertLessEqual(rect.bottom, index.list_top - 4)
        for rect, label, _, _ in index.action_buttons():
            self.assertGreaterEqual(rect.top, index.detail_panel_rect.bottom + 4)
            self.assertLessEqual(ui.body.size(label)[0], rect.width - 12)
        row_bottom = index.list_top + (index.visible_rows - 1) * 33 + 30
        self.assertLess(row_bottom, index.action_buttons()[0][0].top)
        self.assertTrue(index.detail_panel_rect.contains(index.detail_rect))
        self.assertLessEqual(ui.small.size(index.footer_text().split('\n')[0])[0], 432)
        self.app.render()


if __name__ == '__main__':
    unittest.main()
