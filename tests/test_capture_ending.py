"""Capture effects, one-time natural endings, settings and in-place unlocks."""
from copy import deepcopy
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
from fih.core.settings import DisplaySettings
from fih.screens.abyss import AbyssState, VictoryState
from fih.screens.boss import BossState
from fih.screens.capture import BossCaptureState
from fih.screens.ending import EndingState
from fih.screens.harbor import HarborState
from fih.screens.main_menu import MainMenuState
from fih.screens.overlays import MessageState, RegionUnlockedState, PauseState
from fih.screens.settings import SettingsState
from tests.helpers.legendary_fixture import prepared_progress


class CaptureEndingTests(unittest.TestCase):
    def setUp(self):
        self.directory=tempfile.TemporaryDirectory()
        self.config=Config(audio_enabled=False,window_size=(480,270),save_path=Path(self.directory.name)/'progress.json')
        self.app=GameApp(self.config)

    def tearDown(self):
        self.app.close()
        self.directory.cleanup()

    def shore(self, region='level_01'):
        self.app.progress=prepared_progress(self.app.data,region)
        self.app.states.reset(AbyssState(self.app) if region=='final_boss' else HarborState(self.app))
        return self.app.states.current

    def win(self):
        shore=self.app.states.stack[0]
        boss_id=self.app.data.levels[self.app.progress.current_region]['boss_id']
        fight=BossState(self.app,shore,boss_id)
        self.app.states.push(fight)
        fight.encounter.state='captured'
        self.app.states.update(.01)
        return fight

    def dismiss_capture(self):
        state=self.app.states.current
        self.assertIsInstance(state,BossCaptureState)
        self.app.states.update(2)
        self.app.render()
        self.app.handle_events([pygame.event.Event(pygame.KEYDOWN,key=pygame.K_RETURN)])

    def test_catch_animation_changes_then_popup_names_the_boss_and_island(self):
        self.shore()
        self.win()
        capture=self.app.states.current
        self.assertIsInstance(capture,BossCaptureState)
        self.app.render();first=pygame.image.tobytes(self.app.canvas,'RGB')
        self.app.states.update(.6);self.app.render()
        self.assertNotEqual(first,pygame.image.tobytes(self.app.canvas,'RGB'))
        self.app.states.update(2)
        with patch.object(self.app.ui,'label',wraps=self.app.ui.label) as labels:
            self.app.render()
        shown=[call.args[1] for call in labels.call_args_list]
        self.assertIn('Ancient Catfish',shown)
        self.assertIn('Caught at Balaring Harbor',shown)
        self.assertEqual(self.app.saves.load().discoveries['ancient_catfish'],1)
        self.dismiss_capture()
        self.assertIsInstance(self.app.states.current,RegionUnlockedState)

    def test_repeat_catches_animate_and_notify_without_awarding_again(self):
        shore=self.shore()
        self.win();self.dismiss_capture()
        self.app.states.pop()
        gold=self.app.progress.gold
        self.win();self.dismiss_capture()
        self.assertIs(self.app.states.current,shore)
        self.assertEqual(self.app.progress.discoveries['ancient_catfish'],2)
        self.assertEqual(self.app.progress.gold,gold)

    def test_final_ending_runs_once_and_does_not_repeat_on_rematch_or_reload(self):
        self.shore('final_boss')
        self.win();self.dismiss_capture()
        ending=self.app.states.current
        self.assertIsInstance(ending,EndingState)
        self.assertTrue(self.app.saves.load().ending_seen)
        self.app.states.update(15)
        self.app.render();first=pygame.image.tobytes(self.app.canvas,'RGB')
        self.app.states.update(3);self.app.render()
        self.assertNotEqual(first,pygame.image.tobytes(self.app.canvas,'RGB'))
        self.app.handle_events([pygame.event.Event(pygame.KEYDOWN,key=pygame.K_ESCAPE)])
        self.assertIsInstance(self.app.states.current,VictoryState)
        self.app.travel('final_boss')
        self.win();self.dismiss_capture()
        self.assertIsInstance(self.app.states.current,AbyssState)
        self.assertEqual(self.app.progress.discoveries['abyssal_serpent'],2)
        self.app.close();self.app=GameApp(self.config)
        self.app.handle_events([pygame.event.Event(pygame.KEYDOWN,key=pygame.K_RETURN)])
        self.assertIsInstance(self.app.states.current,AbyssState)
        self.assertTrue(self.app.progress.ending_seen)

    def test_cheat_stays_in_place_and_does_not_consume_the_natural_ending(self):
        shore=self.shore('level_03')
        shore.player.x=self.app.progress.player_x=681
        shore.player.facing=-1
        shore.selected_slot=-1;shore.sync_held_rod()
        before=(self.app.progress.current_region,shore.player.x,shore.camera,self.app.progress.time_minutes)
        self.app.apply_cheat('BALIKPASSION')
        self.assertIsInstance(self.app.states.current,MessageState)
        self.assertEqual(self.app.states.current.title,'Everything unlocked')
        current=self.app.states.stack[0]
        self.assertEqual((self.app.progress.current_region,current.player.x,current.camera,self.app.progress.time_minutes),before)
        self.assertEqual(current.player.facing,-1)
        self.assertEqual(current.selected_slot,-1)
        self.assertFalse(self.app.progress.ending_seen)
        self.assertEqual(self.app.progress.gold,1_000_000)
        self.app.states.pop()
        self.app.travel('final_boss')
        self.win();self.dismiss_capture()
        self.assertIsInstance(self.app.states.current,EndingState)

    def test_capture_options_work_independently_and_both_off_are_immediate(self):
        for animate,popup in ((False,True),(True,False),(False,False)):
            with self.subTest(animate=animate,popup=popup):
                self.shore()
                self.app.display_settings.boss_animations=animate
                self.app.display_settings.boss_notifications=popup
                self.win()
                if not animate and not popup:
                    self.assertIsInstance(self.app.states.current,HarborState)
                else:
                    capture=self.app.states.current
                    self.assertIsInstance(capture,BossCaptureState)
                    self.assertEqual(capture.animate,animate)
                    self.assertEqual(capture.show_popup,popup)
                    self.app.states.update(2)
                    if popup:
                        self.assertIs(self.app.states.current,capture)
                        self.dismiss_capture()
                    else:
                        self.assertIsInstance(self.app.states.current,HarborState)
                self.assertEqual(self.app.saves.load().discoveries['ancient_catfish'],1)

    def test_first_natural_ending_still_runs_with_capture_effects_disabled(self):
        self.shore('final_boss')
        self.app.display_settings.boss_animations=False
        self.app.display_settings.boss_notifications=False
        self.win()
        self.assertIsInstance(self.app.states.current,EndingState)

    def test_settings_persist_and_are_available_from_title_and_pause(self):
        title=self.app.states.current
        self.assertIn('Settings',[item.label for item in title.menu.items])
        settings=SettingsState(self.app)
        self.app.states.push(settings)
        settings.toggle('boss_animations')
        settings.toggle('boss_notifications')
        self.app.render()
        loaded=DisplaySettings(Path(self.directory.name)/'display-settings.json')
        self.assertFalse(loaded.boss_animations)
        self.assertFalse(loaded.boss_notifications)
        self.shore()
        self.app.states.push(PauseState(self.app))
        self.assertIn('Settings',[item.label for item in self.app.states.current.menu.items])
        self.app.render()
        self.app.close();self.app=GameApp(self.config)
        self.assertFalse(self.app.display_settings.boss_animations)
        self.assertFalse(self.app.display_settings.boss_notifications)

    def test_legacy_winner_save_is_recognized_without_replaying_the_ending(self):
        self.shore()
        self.app.apply_cheat('BALIKPASSION')
        raw=self.app.progress.to_dict()
        del raw['ending_seen']
        self.config.save_path.write_text(json.dumps(raw))
        loaded=self.app.saves.load()
        self.assertTrue(loaded.ending_seen)
        invalid=Progress(ending_seen=True)
        self.assertFalse(self.app.saves.save(invalid))

    def test_failed_final_reward_save_does_not_mark_ending_or_start_effects(self):
        shore=self.shore('final_boss')
        fight=BossState(self.app,shore,'abyssal_serpent')
        self.app.states.push(fight)
        fight.encounter.state='captured'
        with patch.object(fight.progression,'save',return_value=False):
            self.app.states.update(.01)
        self.assertIs(self.app.states.current,fight)
        self.assertFalse(self.app.progress.ending_seen)
        self.assertFalse(fight.rewarded)
        fight.confirm()
        self.assertIsInstance(self.app.states.current,BossCaptureState)
        self.assertTrue(self.app.saves.load().ending_seen)

    def test_scrolling_can_be_accelerated_and_finishes_without_another_reward(self):
        self.shore('final_boss');self.win();self.dismiss_capture()
        ending=self.app.states.current
        before=deepcopy(self.app.progress.to_dict())
        with patch('pygame.key.get_pressed',return_value={pygame.K_SPACE:False}):
            ending.update(0)
        keys={pygame.K_SPACE:True}
        with patch('pygame.key.get_pressed',return_value=keys):
            ending.update(1)
        self.assertEqual(ending.scroll,4*ending.SCROLL_SPEED)
        ending.scroll=ending.total_height+300
        ending.update(.01)
        self.assertIsInstance(self.app.states.current,VictoryState)
        self.assertEqual(self.app.progress.to_dict(),before)

    def test_credits_are_slower_and_do_not_accelerate_from_a_carried_reeling_key(self):
        self.shore('final_boss');self.win();self.dismiss_capture()
        ending=self.app.states.current
        self.assertLessEqual(ending.SCROLL_SPEED,8)
        with patch('pygame.key.get_pressed',return_value={pygame.K_SPACE:True}):
            ending.update(2)
        self.assertEqual(ending.scroll,2*ending.SCROLL_SPEED)
        with patch('pygame.key.get_pressed',return_value={pygame.K_SPACE:False}):
            ending.update(0)
        with patch('pygame.key.get_pressed',return_value={pygame.K_SPACE:True}):
            ending.update(1)
        self.assertEqual(ending.scroll,6*ending.SCROLL_SPEED)

    def test_animation_off_leaves_a_static_catch_popup(self):
        self.shore()
        self.app.display_settings.boss_animations=False
        self.win()
        self.app.render()
        area=pygame.Rect(44,25,392,220)
        before=pygame.image.tobytes(self.app.canvas.subsurface(area),'RGB')
        self.app.states.update(.6)
        self.app.render()
        self.assertEqual(before,pygame.image.tobytes(self.app.canvas.subsurface(area),'RGB'))

    def test_old_and_invalid_display_settings_have_safe_capture_defaults(self):
        path=Path(self.directory.name)/'display-settings.json'
        path.write_text('{"fullscreen": false}')
        prefs=DisplaySettings(path)
        self.assertTrue(prefs.boss_animations)
        self.assertTrue(prefs.boss_notifications)
        path.write_text('{"fullscreen": false, "boss_animations": "false"}')
        prefs=DisplaySettings(path)
        self.assertTrue(prefs.error)
        self.assertTrue(prefs.boss_animations)
