"""Rarity identity stays consistent across visible cues without leaking fish."""
from array import array
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

os.environ['SDL_VIDEODRIVER']='dummy';os.environ['SDL_AUDIODRIVER']='dummy';os.environ['PYGAME_HIDE_SUPPORT_PROMPT']='1'
import pygame

from fih.audio.manager import AudioManager
from fih.app import GameApp
from fih.core.config import Config
from fih.ui.rarity import COLORS, rarity_color
from fih.core.save import Progress
from fih.screens.fish_inventory import FishInventoryState
from fih.screens.fishing import FishingState
from fih.screens.harbor import HarborState
from fih.screens.index import FishIndexState


class RarityVisualTests(unittest.TestCase):
    def setUp(self):
        self.directory=tempfile.TemporaryDirectory()
        self.app=GameApp(Config(audio_enabled=False,window_size=(480,270),save_path=Path(self.directory.name)/'progress.json'))
        self.app.progress=Progress(player_x=645)
        self.app.states.reset(HarborState(self.app));self.shore=self.app.states.current

    def tearDown(self):self.app.close();self.directory.cleanup()

    def sample_fish(self,rarity):
        return next(f for f in self.app.data.fish.values() if f['rarity']==rarity)

    def test_all_seven_alert_colors_are_distinct_cached_and_crisp(self):
        self.assertEqual(len(set(COLORS.values())),7)
        self.assertEqual(rarity_color('Legendary'),(239,185,78))
        panel=self.app.reeling_panel
        for rarity in COLORS:
            alert=panel.secret_alert(0) if rarity=='secret' else panel.alerts[rarity]
            pixels=pygame.image.tobytes(alert,'RGBA')
            self.assertEqual(set(pixels[3::4]),{0,255})
            self.assertIn(bytes((*rarity_color(rarity),255)),pixels)
        first=FishingState(self.app,self.shore,'harbor_pier')
        with patch('pygame.image.load',side_effect=AssertionError('reloaded alert')):
            second=FishingState(self.app,self.shore,'harbor_pier')
        self.assertIs(first.alerts,second.alerts)
        self.assertNotEqual(pygame.image.tobytes(panel.alerts['common'],'RGBA'),pygame.image.tobytes(panel.alerts['trash'],'RGBA'))

    def test_catch_summary_and_popup_use_the_species_rarity_color(self):
        for rarity in COLORS:
            fish=self.sample_fish(rarity)
            self.shore.record_catch(fish,{'weight_kg':fish['weight_min_kg']},.12)
            with patch.object(self.app.ui,'label',wraps=self.app.ui.label) as labels:
                self.app.render()
            for text in (fish['name'],rarity.title()):
                self.assertTrue(any(call.args[1]==text and call.kwargs.get('color')==rarity_color(rarity) for call in labels.call_args_list))
            if rarity=='legendary':continue # permanent boss trophies use the summary
            state=FishingState(self.app,self.shore,'harbor_pier');self.app.states.push(state)
            state.session.species=fish;state.session.catch={'fish_id':fish['id'],'weight_kg':fish['weight_min_kg']}
            state.session.state='caught';state.session.new_discovery=True
            state.fish_image=self.app.assets.image(fish['sprite'])
            self.shore.player.set_action('catch_success');self.shore.player.action_time=1.1
            with patch.object(self.app.ui,'label',wraps=self.app.ui.label) as labels:self.app.render()
            self.assertTrue(any(call.args[1]==rarity.title() and call.kwargs.get('color')==rarity_color(rarity) for call in labels.call_args_list))
            self.app.states.pop()

    def test_inventory_and_hotbar_swatch_matches_rarity_and_keeps_favorites(self):
        p=self.app.progress
        rarities=('common','uncommon','rare','epic','secret','trash')
        p.inventory_fish=[{'fish_id':self.sample_fish(r)['id'],'weight_kg':self.sample_fish(r)['weight_min_kg'],'favorite':True} for r in rarities]
        self.shore.refresh_hotbar()
        image=pygame.Surface((480,270));self.shore.draw(image)
        for index,item in enumerate(self.shore.hotbar):
            if item and item[0]=='fish':
                rect=self.shore.hotbar_slot_rect(index)
                fish=self.app.data.fish[p.inventory_fish[item[1]]['fish_id']]
                self.assertEqual(tuple(image.get_at((rect.centerx,rect.bottom-4)))[:3],rarity_color(fish['rarity']))
        inventory=FishInventoryState(self.app,self.shore);inventory.draw(image)
        for index,rarity in enumerate(rarities):
            rect=inventory.fish_slot_rect(index)
            self.assertEqual(tuple(image.get_at((rect.centerx,rect.bottom-4)))[:3],rarity_color(rarity))
            # A favorite star remains in its own corner, separate from the strip.
            mark=self.app.ui.favorite_marks[True]
            self.assertEqual(image.get_at((rect.right-6,rect.y+3)),mark.get_at((3,1)))

    def test_locked_index_entries_keep_their_clue_only(self):
        index=FishIndexState(self.app)
        self.assertTrue(all('rarity' not in row for row in index.rows))
        self.app.progress.discoveries['anchovy']=1
        index.rebuild();row=next(row for row in index.rows if row['id']=='anchovy')
        self.assertEqual(row['rarity'],'common')
        self.assertTrue(all('rarity' not in r for r in index.rows if r['id']!='anchovy'))


class RarityVoiceTests(unittest.TestCase):
    def test_instruments_differ_and_busy_channels_cannot_hide_a_bite(self):
        audio=AudioManager()
        try:
            self.assertEqual({audio.tracks[k]['voice'] for k in audio.BITE_SOUNDS.values()},set(COLORS))
            for rarity in COLORS:
                self.assertEqual(audio.tracks[audio.CATCH_SOUNDS[rarity]]['voice'],rarity)
            for index in range(2,pygame.mixer.get_num_channels()):pygame.mixer.Channel(index).play(audio.sound('cast'),loops=-1)
            with patch('pygame.mixer.Sound',side_effect=AssertionError('loaded during bite')):
                for rarity,key in audio.BITE_SOUNDS.items():
                    channel=audio.bite(rarity)
                    self.assertIs(channel.get_sound(),audio.sound(key))
                    samples=array('h',audio.sound(key).get_raw())
                    self.assertGreater(max(abs(v) for v in samples),1000)
                    self.assertLess(max(abs(v) for v in samples),.31*32767)
        finally:audio.stop();pygame.mixer.quit()


if __name__=='__main__':unittest.main()
