"""Equipment hotbar, expandable catches, held rods and dedicated start screens."""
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
from fih.world.player import Player
from fih.screens.harbor import HarborState
from fih.screens.bag import BagState
from fih.screens.index import FishIndexState
from fih.screens.fish_inventory import FishInventoryState
from fih.screens.fishing import FishingState
from fih.screens.main_menu import MainMenuState
from fih.screens.character import CharacterSelectState


class EquipmentInventoryTests(unittest.TestCase):
    def setUp(self):
        self.directory = tempfile.TemporaryDirectory()
        self.app = GameApp(Config(window_size=(480, 270), audio_enabled=False,
            save_path=Path(self.directory.name) / 'progress.json'))
        self.app.progress = Progress(player_x=645, owned_rods=['wooden_rod', 'copper_rod'],
            bait_quantities={'worm': 3}, inventory_fish=[{'fish_id': 'sardine', 'weight_kg': .3}])
        self.app.states.reset(HarborState(self.app))
        self.shore = self.app.states.current

    def tearDown(self):
        self.app.close()
        self.directory.cleanup()

    def press(self, key):
        self.app.handle_events([pygame.event.Event(pygame.KEYDOWN, key=key), pygame.event.Event(pygame.KEYUP, key=key)])

    def click(self, rect):
        self.app.handle_events([pygame.event.Event(pygame.MOUSEBUTTONDOWN, button=1, pos=rect.center)])

    def test_slots_one_two_three_open_the_right_items_and_only_a_held_rod_can_cast(self):
        self.assertEqual([item[0] for item in self.shore.hotbar], ['rod', 'bag', 'index', 'fish'])
        self.assertEqual(self.shore.player.held_rod_id, 'wooden_rod')
        self.press(pygame.K_2)
        self.assertIsInstance(self.app.states.current, BagState)
        self.assertEqual(self.app.states.current.TABS, ('rods', 'bait'))
        self.press(pygame.K_2)
        self.assertEqual(self.shore.player.held_rod_id, 'wooden_rod')
        self.press(pygame.K_1)
        self.assertIsNone(self.shore.player.held_rod_id)
        before = copy.deepcopy(self.app.progress.to_dict())
        self.press(pygame.K_f)
        self.assertIs(self.app.states.current, self.shore)
        self.assertIn('Hold your rod', self.shore.notice)
        self.assertEqual(self.app.progress.to_dict(), before)
        self.click(self.shore.hotbar_slot_rect(2))
        self.assertIsInstance(self.app.states.current, FishIndexState)
        self.press(pygame.K_3)
        self.press(pygame.K_f)
        self.assertIs(self.app.states.current, self.shore)
        with self.assertRaisesRegex(ValueError, 'Select your rod'):
            FishingState(self.app, self.shore, 'harbor_pier')
        self.press(pygame.K_1)
        self.assertEqual(self.shore.player.held_rod_id, 'wooden_rod')
        self.press(pygame.K_4)
        self.assertIsNone(self.shore.player.held_rod_id)
        self.press(pygame.K_f)
        self.assertIs(self.app.states.current, self.shore)
        self.press(pygame.K_1)
        self.press(pygame.K_f)
        self.assertIsInstance(self.app.states.current, FishingState)

    def test_equipping_a_different_rod_updates_visible_held_rod_saved_gear_and_actual_cast(self):
        self.press(pygame.K_2)
        bag = self.app.states.current
        self.press(pygame.K_DOWN)
        self.press(pygame.K_RETURN)
        self.press(pygame.K_TAB)
        self.press(pygame.K_RETURN)
        self.press(pygame.K_2)
        self.assertEqual(self.shore.selected_slot, 0)
        self.assertEqual(self.shore.player.held_rod_id, 'copper_rod')
        self.assertEqual(self.app.saves.load().equipped_rod, 'copper_rod')
        self.assertEqual(self.app.saves.load().equipped_bait, 'worm')
        self.assertEqual([item[1] for item in self.shore.hotbar if item and item[0] == 'rod'], ['copper_rod'])
        self.press(pygame.K_f)
        self.assertEqual(self.app.states.current.session.rod['id'], 'copper_rod')
        self.assertEqual(self.app.states.current.session.bait['id'], 'worm')

    def test_legacy_unequipped_rod_has_no_avatar_rod_and_slot_one_cannot_equip_it(self):
        self.app.progress.equipped_rod = None
        self.assertTrue(self.app.saves.save(self.app.progress))
        self.shore.refresh_hotbar()
        self.press(pygame.K_2)
        bag = self.app.states.current
        self.assertNotIn('Put away', [item[1] for item in bag.action_buttons()])
        self.press(pygame.K_2)
        self.assertIsNone(self.shore.hotbar[0])
        self.assertIsNone(self.shore.player.held_rod_id)
        self.press(pygame.K_1)
        self.press(pygame.K_f)
        self.assertIs(self.app.states.current, self.shore)
        self.assertIsNone(self.app.progress.equipped_rod)
        self.assertEqual(self.app.progress.bait_quantities['worm'], 3)

    def test_backtick_inventory_contains_all_catches_with_legacy_paging_and_freezes_world(self):
        p = self.app.progress
        p.inventory_fish = [{'fish_id': 'sardine', 'weight_kg': .3 + (index%20) / 100} for index in range(35)]
        before = copy.deepcopy(p.to_dict())
        self.click(self.shore.inventory_rect)
        inventory = self.app.states.current
        self.assertIsInstance(inventory, FishInventoryState)
        self.assertEqual(inventory.catches, tuple(p.inventory_fish))
        self.assertEqual(inventory.PANEL_RECT.bottom, self.shore.HOTBAR_RECT.top)
        for index in range(30):
            self.assertTrue(inventory.PANEL_RECT.contains(inventory.fish_slot_rect(index)))
        self.app.states.update(50)
        self.assertEqual(p.to_dict(), before)
        self.press(pygame.K_END)
        self.assertEqual((inventory.selected, inventory.page), (34, 1))
        self.press(pygame.K_HOME)
        self.click(inventory.fish_slot_rect(7))
        self.assertEqual(inventory.selected, 7)
        self.app.render()
        self.press(pygame.K_BACKQUOTE)
        self.assertIs(self.app.states.current, self.shore)
        self.assertEqual(p.to_dict(), before)
        self.press(pygame.K_BACKQUOTE)
        self.press(pygame.K_2)
        self.assertIsInstance(self.app.states.current, BagState)

    def test_visible_rod_is_mirrored_for_both_characters_and_walking_without_reloads(self):
        for character in ('boy', 'girl'):
            player = Player(self.app.assets, character, 50, 64)
            for rod_id in ('wooden_rod', 'copper_rod'):
                rod = self.app.data.rods[rod_id]
                player.set_held_rod(rod)
                for facing in (-1, 1):
                    player.facing = facing
                    for walking in (False, True):
                        player.direction = facing if walking else 0
                        with patch('pygame.image.load', side_effect=AssertionError('Reload during draw')):
                            surface = pygame.Surface((100, 100), pygame.SRCALPHA)
                            player.draw(surface, 0)
                        bounds = surface.get_bounding_rect()
                        rect = player.screen_rect()
                        self.assertTrue(bounds.left < rect.left if facing < 0 else bounds.right > rect.right)
                        self.assertEqual(set(pygame.image.tobytes(surface, 'RGBA')[3::4]), {0, 255})

    def test_start_screens_do_not_render_the_harbor_and_prompt_font_is_compact(self):
        self.app.states.reset(MainMenuState(self.app))
        with patch.object(self.app.world, 'draw', side_effect=AssertionError('Harbor behind start screen')):
            self.app.render()
            self.app.states.current.new_game()
            self.assertIsInstance(self.app.states.current, CharacterSelectState)
            self.app.render()
        self.assertEqual(self.app.ui.prompt.get_height(), 8)
        self.assertLess(self.app.ui.prompt.size('F: Cast')[0], self.app.ui.caption.size('F: Cast')[0])
        self.assertEqual(self.shore.INVENTORY_LABEL, '`: Inventory')


if __name__ == '__main__':
    unittest.main()
