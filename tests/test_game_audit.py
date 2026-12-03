"""Confirmed whole-game input, error recovery and corrupt-file regressions."""
import json
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

os.environ['SDL_VIDEODRIVER']='dummy'
os.environ['SDL_AUDIODRIVER']='dummy'
os.environ['PYGAME_HIDE_SUPPORT_PROMPT']='1'
import pygame
from fih.app import GameApp
from fih.core.config import Config
from fih.core.save import Progress
from fih.core.settings import SoundSettings
from fih.screens.harbor import HarborState
from fih.screens.character import CharacterSelectState
from fih.screens.main_menu import MainMenuState
from fih.screens.economy import EconomyState
from fih.screens.overlays import PauseState,MessageState


class WholeGameAuditTests(unittest.TestCase):
    def setUp(self):
        self.directory=tempfile.TemporaryDirectory()
        self.path=Path(self.directory.name)/'progress.json'
        self.app=GameApp(Config(audio_enabled=False,window_size=(480,270),save_path=self.path))

    def tearDown(self):
        self.app.close();self.directory.cleanup()

    def press(self,key,repeat=False):
        self.app.handle_events([pygame.event.Event(pygame.KEYDOWN,key=key,repeat=repeat)])

    def shore(self):
        self.app.progress=Progress(gold=1000)
        self.app.states.reset(HarborState(self.app))
        return self.app.states.current

    def test_held_confirm_cannot_start_an_unintended_new_adventure(self):
        self.press(pygame.K_RETURN)
        self.assertIsInstance(self.app.states.current,CharacterSelectState)
        self.press(pygame.K_RETURN,repeat=True)
        self.assertIsInstance(self.app.states.current,CharacterSelectState)
        self.assertFalse(self.path.exists())
        self.press(pygame.K_RETURN)
        self.assertIsInstance(self.app.states.current,HarborState)

    def test_shop_confirm_repeat_does_not_charge_for_extra_bait_or_sell_next_fish(self):
        self.shore();p=self.app.progress
        shop=EconomyState(self.app,'bait');self.app.states.push(shop)
        bait_id=shop.rows[0]['id']
        self.press(pygame.K_RETURN)
        after=(p.gold,p.bait_quantities[bait_id])
        self.press(pygame.K_RETURN,repeat=True)
        self.assertEqual((p.gold,p.bait_quantities[bait_id]),after)
        self.app.states.pop()
        p.inventory_fish=[{'fish_id':'sardine','weight_kg':.2},{'fish_id':'sardine','weight_kg':.3}]
        p.discoveries={'sardine':2}
        self.app.states.push(EconomyState(self.app,'sell'))
        self.press(pygame.K_RETURN)
        gold=p.gold
        self.press(pygame.K_RETURN,repeat=True)
        self.assertEqual(len(p.inventory_fish),1)
        self.assertEqual(p.gold,gold)

    def test_navigation_key_repeat_is_allowed_but_sell_shortcut_requires_fresh_press(self):
        self.shore();p=self.app.progress
        p.inventory_fish=[{'fish_id':'sardine','weight_kg':.2},{'fish_id':'sardine','weight_kg':.3}]
        p.discoveries={'sardine':2}
        shop=EconomyState(self.app,'sell');self.app.states.push(shop)
        self.press(pygame.K_DOWN,repeat=True)
        self.assertEqual(shop.selected,1)
        self.press(pygame.K_s,repeat=True)
        self.assertEqual(len(p.inventory_fish),2)
        self.press(pygame.K_s)
        self.assertEqual(len(p.inventory_fish),2)
        self.press(pygame.K_RIGHT)
        self.press(pygame.K_RETURN)
        self.assertFalse(p.inventory_fish)

    def test_held_escape_does_not_reopen_pause_after_resuming(self):
        shore=self.shore();self.press(pygame.K_ESCAPE)
        self.assertIsInstance(self.app.states.current,PauseState)
        self.press(pygame.K_ESCAPE)
        self.assertIs(self.app.states.current,shore)
        self.press(pygame.K_ESCAPE,repeat=True)
        self.assertIs(self.app.states.current,shore)

    def test_repeated_failed_quit_keeps_one_error_dialog_and_recovers(self):
        shore=self.shore()
        with patch.object(self.app.saves,'save',return_value=False):
            for _ in range(3):self.app.request_quit()
        self.assertTrue(self.app.running)
        self.assertIsInstance(self.app.states.current,MessageState)
        self.assertEqual(len(self.app.states.stack),2)
        self.press(pygame.K_F1)
        with patch.object(self.app.saves,'save',return_value=False):
            self.app.request_quit()
        self.assertEqual(len(self.app.states.stack),3)
        self.press(pygame.K_ESCAPE)
        self.press(pygame.K_ESCAPE)
        self.assertIs(self.app.states.current,shore)
        self.app.request_quit()
        self.assertFalse(self.app.running)
        self.assertIsNotNone(self.app.saves.load())

    def test_corrupt_sound_settings_use_soft_defaults_instead_of_crashing_boot(self):
        path=Path(self.directory.name)/'sound-settings.json'
        for raw in (json.dumps({'master':10**500}),'['*1500+'0'+']'*1500):
            path.write_text(raw,encoding='utf-8')
            settings=SoundSettings(path)
            self.assertEqual(settings.values,{'master':1.0,'music':.45,'ambience':.30,'sfx':.80})
            self.assertTrue(settings.error)
            self.assertEqual(path.read_text(encoding='utf-8'),raw)

    def test_corrupt_clock_is_rejected_before_it_can_crash_continuing_the_game(self):
        document=Progress().to_dict();document['day']=10**306
        self.path.write_text(json.dumps(document),encoding='utf-8');before=self.path.read_bytes()
        self.assertIsNone(self.app.saves.load())
        self.assertTrue(self.app.saves.error)
        self.assertEqual(self.path.read_bytes(),before)

    def test_unreadable_adventure_has_clear_menu_notice_without_overwriting_it(self):
        self.path.write_text('{broken',encoding='utf-8');before=self.path.read_bytes()
        self.app.states.reset(MainMenuState(self.app))
        menu=self.app.states.current
        self.assertIsNone(menu.saved)
        self.assertEqual(menu.save_notice,'Save could not load. Original kept.')
        self.assertNotIn('Continue',[item.label for item in menu.menu.items])
        with patch.object(self.app.ui,'label',wraps=self.app.ui.label) as labels:
            self.app.render()
        self.assertTrue(any(call.args[1]==menu.save_notice for call in labels.call_args_list))
        self.assertEqual(self.path.read_bytes(),before)
        self.assertTrue(self.app.saves.save(Progress()))
        self.app.states.reset(MainMenuState(self.app))
        self.assertEqual(self.app.states.current.save_notice,'')
        self.assertIn('Continue',[item.label for item in self.app.states.current.menu.items])

    def test_oversized_position_reports_failed_save_and_preserves_previous_file(self):
        self.assertTrue(self.app.saves.save(Progress(gold=12)))
        before=self.path.read_bytes()
        progress=Progress(player_x=10**500)
        self.assertFalse(self.app.saves.save(progress))
        self.assertEqual(self.path.read_bytes(),before)


if __name__=='__main__':unittest.main()
