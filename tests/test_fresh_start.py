"""A new adventure stows its starting rod; dock wording keeps real gates."""
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

os.environ['SDL_VIDEODRIVER']='dummy';os.environ['SDL_AUDIODRIVER']='dummy';os.environ['PYGAME_HIDE_SUPPORT_PROMPT']='1'
import pygame
from fih.app import GameApp
from fih.core.config import Config
from fih.gameplay.progression import Progression
from fih.screens.character import CharacterSelectState
from fih.screens.fishing import FishingState
from fih.screens.harbor import HarborState


class FreshStartTests(unittest.TestCase):
    def setUp(self):
        self.directory=tempfile.TemporaryDirectory()
        self.app=GameApp(Config(window_size=(480,270),audio_enabled=False,save_path=Path(self.directory.name)/'progress.json'))

    def tearDown(self):self.app.close();self.directory.cleanup()

    def press(self,key):
        self.app.handle_events([pygame.event.Event(pygame.KEYDOWN,key=key),pygame.event.Event(pygame.KEYUP,key=key)])

    def start(self,character=0):
        self.app.states.reset(CharacterSelectState(self.app));self.app.states.current.selected=character
        self.press(pygame.K_RETURN);return self.app.states.current

    def test_both_characters_start_empty_handed_and_bag_does_not_select_a_rod(self):
        for character in (0,1):
            with self.subTest(character=character):
                shore=self.start(character)
                self.assertIsInstance(shore,HarborState)
                self.assertFalse(shore.using_rod);self.assertEqual(shore.selected_slot,-1)
                self.assertIsNone(shore.player.held_rod_id)
                self.assertEqual(self.app.progress.equipped_rod,'wooden_rod')
                self.assertIn('wooden_rod',self.app.saves.load().owned_rods)
                self.press(pygame.K_2);self.press(pygame.K_2)
                self.assertFalse(shore.using_rod);self.assertIsNone(shore.player.held_rod_id)
                self.press(pygame.K_1)
                self.assertTrue(shore.using_rod);self.assertEqual(shore.player.held_rod_id,'wooden_rod')
                self.press(pygame.K_1);self.assertFalse(shore.using_rod)

    def test_fresh_start_cannot_cast_until_slot_one_is_selected(self):
        shore=self.start();zone=next(z for z in self.app.world.map['fishing_zones'] if z['id']=='harbor_pier')
        shore.player.x=self.app.progress.player_x=(zone['x_min']+zone['x_max'])/2
        shore.camera=self.app.world.camera_for(shore.player.x)
        self.press(pygame.K_f);self.assertIs(self.app.states.current,shore)
        self.assertIn('Hold your rod',shore.notice)
        self.press(pygame.K_1);self.press(pygame.K_f)
        self.assertIsInstance(self.app.states.current,FishingState)

    def test_legendary_requirement_caption_is_removed_without_removing_boss_gate(self):
        shore=self.start();self.press(pygame.K_1);shore.notice_time=0
        zone=next(z for z in self.app.world.map['fishing_zones'] if z['kind']=='legendary')
        shore.player.x=self.app.progress.player_x=(zone['x_min']+zone['x_max'])/2
        shore.camera=self.app.world.camera_for(shore.player.x)
        with patch.object(shore,'draw_player_text',wraps=shore.draw_player_text) as messages:self.app.render()
        shown=[call.args[1] for call in messages.call_args_list]
        self.assertIn('F: Cast',shown)
        self.assertFalse(any('requirements' in line.lower() for line in shown))
        self.assertFalse(Progression(self.app.data,self.app.progress,self.app.saves.save).boss_ready('ancient_catfish',zone['id'],'day'))


if __name__=='__main__':unittest.main()
