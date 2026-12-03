"""No catch spoilers, optional discovered secrets, and soft cached timing audio."""
from array import array
import copy
import hashlib
import os
from pathlib import Path
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

os.environ['SDL_VIDEODRIVER']='dummy'
os.environ['SDL_AUDIODRIVER']='dummy'
os.environ['PYGAME_HIDE_SUPPORT_PROMPT']='1'
import pygame

from fih.audio.manager import AudioManager
from fih.app import GameApp
from fih.core.config import Config
from fih.core.save import Progress
from fih.screens.fishing import FishingState
from fih.screens.harbor import HarborState
from fih.screens.index import FishIndexState


class FishingPresentationTests(unittest.TestCase):
    def setUp(self):
        self.directory=tempfile.TemporaryDirectory()
        self.app=GameApp(Config(audio_enabled=False,window_size=(480,270),
            save_path=Path(self.directory.name)/'progress.json'))
        self.app.progress=Progress(player_x=645)
        self.app.states.reset(HarborState(self.app))

    def tearDown(self):
        self.app.close()
        self.directory.cleanup()

    def test_tracking_renderer_never_discloses_passed_fish_sprite_or_changes_physics(self):
        reel=SimpleNamespace(fish={'rarity':'common','progress_speed_penalty_pct':0},bar_height=36,
            bar_y=62,fish_y=62,progress=30,elapsed=.2,ready_remaining=0)
        before=copy.deepcopy(vars(reel))
        first=pygame.Surface((480,270));second=first.copy()
        first.fill('black');second.fill('black')
        self.app.reeling_panel.draw(first,reel,self.app.assets.image(self.app.data.fish['anchovy']['sprite']),position=(20,20))
        self.app.reeling_panel.draw(second,reel,self.app.assets.image(self.app.data.fish['night_oarfish']['sprite']),position=(20,20))
        self.assertEqual(pygame.image.tobytes(first,'RGB'),pygame.image.tobytes(second,'RGB'))
        self.assertEqual(vars(reel),before)

    def test_secret_marker_and_exclamation_are_animated_crisp_and_different(self):
        panel=self.app.reeling_panel
        ordinary=self.app.assets.image('assets/fishing/alerts/legendary.png')
        for frames in (panel.secret_markers,panel.secret_alerts):
            self.assertGreater(len({pygame.image.tobytes(frame,'RGBA') for frame in frames}),1)
            for frame in frames:
                self.assertEqual(set(pygame.image.tobytes(frame,'RGBA')[3::4]),{0,255})
        self.assertNotEqual(pygame.image.tobytes(panel.secret_alert(0),'RGBA'),pygame.image.tobytes(ordinary,'RGBA'))

    def test_secret_has_no_index_slot_until_discovered_and_never_changes_progress_total(self):
        p=self.app.progress
        before=FishIndexState(self.app)
        self.assertEqual(len(before.rows),9)
        self.assertNotIn('matt_tilapia',{row['id'] for row in before.rows})
        p.discoveries['matt_tilapia']=2
        self.assertTrue(self.app.saves.save(p))
        self.app.progress=self.app.saves.load()
        after=FishIndexState(self.app)
        self.assertEqual(len(after.rows),10)
        row=next(row for row in after.rows if row['id']=='matt_tilapia')
        self.assertIn('Optional',row['status'])
        self.assertIn('not required for island progress',row['description'])
        self.assertIn('0/9 discovered',after.notice)
        self.assertFalse(p.completed_regions)
        self.assertEqual(p.unlocked_regions,['level_01'])

    def test_shake_timing_audio_fires_once_and_never_uses_menu_clicks(self):
        state=FishingState(self.app,self.app.states.current,'harbor_pier')
        state.session.state='shaking'
        shake=state.session.shake
        shake.elapsed=shake.TARGET_TIME
        with patch.object(self.app.audio,'shake') as melody, patch.object(self.app.audio,'play_sfx') as click:
            state.shake_press(shake.letter)
            state.shake_press(shake.letter)
            melody.assert_called_once_with('Perfect!',shake.letter)
            click.assert_not_called()


class SoftFishingAudioTests(unittest.TestCase):
    def setUp(self):
        self.audio=AudioManager()

    def tearDown(self):
        self.audio.stop()
        pygame.mixer.quit()

    def test_all_timing_notes_are_distinct_non_silent_and_gently_enveloped(self):
        signatures=set()
        for rating in ('perfect','good','early','late'):
            for letter in 'qwer':
                sound=self.audio.sound(f'shake_{rating}_{letter}')
                samples=array('h',sound.get_raw())
                signatures.add(hashlib.sha256(sound.get_raw()).digest())
                self.assertGreater(max(abs(value) for value in samples),1000)
                self.assertLess(max(abs(value) for value in samples),.3*32767)
                self.assertEqual(list(samples[:2]),[0,0])
                self.assertEqual(list(samples[-2:]),[0,0])
        self.assertEqual(len(signatures),16)

    def test_fishing_audio_is_soft_and_fully_cached_before_timing_gameplay(self):
        for key in self.audio.SOFT_EFFECTS:
            samples=array('h',self.audio.sound(key).get_raw())
            self.assertLessEqual(max(abs(value) for value in samples),round(.38*32767))
            self.assertEqual(list(samples[:2]),[0,0])
            self.assertEqual(list(samples[-2:]),[0,0])
        with patch('pygame.mixer.Sound',side_effect=AssertionError('Loaded during gameplay')):
            for rating in ('Perfect!','Good','Early','Late'):
                self.audio.shake(rating,'q')
            self.audio.bite('secret')
            self.audio.catch('secret')
            self.audio.play_sfx('cast')
        self.assertNotEqual(self.audio.sound('secret_bite').get_raw(),self.audio.sound('bite_legendary').get_raw())
        self.assertNotEqual(self.audio.sound('secret_catch').get_raw(),self.audio.sound('captured').get_raw())


if __name__=='__main__':
    unittest.main()
