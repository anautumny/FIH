"""Optional capacity, repeat legends, staged unlocks and non-modal escapes."""
from array import array
import copy
import hashlib
import os
from pathlib import Path
import random
from types import SimpleNamespace
import tempfile
import unittest
from unittest.mock import patch

os.environ['SDL_VIDEODRIVER']='dummy'
os.environ['SDL_AUDIODRIVER']='dummy'
os.environ['PYGAME_HIDE_SUPPORT_PROMPT']='1'
import pygame

from fih.audio.manager import AudioManager
from fih.fishing.rules import optional_weight_bounds, sale_value
from fih.app import GameApp
from fih.core.assets import AssetManager
from fih.core.config import Config
from fih.core.data import GameData
from fih.fishing.session import FishingSession
from fih.gameplay.progression import Progression
from fih.core.save import SaveManager
from fih.screens.abyss import AbyssState
from fih.screens.boss import BossState
from fih.screens.fishing import FishingState
from fih.screens.harbor import HarborState
from fih.screens.overlays import RegionUnlockedState
from tests.helpers.legendary_fixture import prepared_progress


class CatchFlowRulesTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):cls.data=GameData(AssetManager())

    def test_every_rod_can_roll_and_store_every_local_secret_and_global_trash(self):
        for fish in self.data.fish.values():
            if fish['kind'] not in ('secret','trash'):continue
            for rod in self.data.rods.values():
                with self.subTest(fish=fish['id'],rod=rod['id']):
                    region='level_01' if fish.get('global_catch') else fish['level_id']
                    p=prepared_progress(self.data,region)
                    if rod['id']=='leviathan_rod':
                        p.captured_bosses.append('abyssal_serpent');p.discoveries['abyssal_serpent']=1
                        p.completed_regions=list(self.data.levels)[:5];p.unlocked_regions=list(self.data.levels)
                        for f in self.data.indexed_fish:p.discoveries[f['id']]=1
                        p.captured_bosses=list(self.data.bosses)
                    if rod['id'] not in p.owned_rods:p.owned_rods.append(rod['id'])
                    p.equipped_rod=rod['id']
                    spot=self.data.fish[self.data.levels[region]['boss_id']]['spot_id']
                    s=FishingSession(self.data,p,spot,'day',random.Random(71))
                    ids=[f['id'] for f,_ in s.optional_distribution]
                    self.assertIn(fish['id'],ids)
                    index=ids.index(fish['id'])
                    boundary=sum(chance for _,chance in s.optional_distribution[:index])
                    s.state='shaking';s.shake.hits=s.shake.required
                    with patch.object(s.rules,'boss_ready',return_value=False),patch.object(s.rng,'random',return_value=boundary+fish['fixed_bite_chance']/2):
                        self.assertEqual(s.tick(0,False,'day'),'bite')
                    self.assertEqual(s.catch['fish_id'],fish['id'])
                    self.assertGreaterEqual(s.catch['weight_kg'],.01)
                    self.assertLessEqual(s.catch['weight_kg'],min(rod['max_kg'],fish['weight_max_kg']))
                    self.assertEqual(s.catch_probability,fish['fixed_bite_chance'])
                    p.inventory_fish.append({'fish_id':fish['id'],'weight_kg':s.catch['weight_kg']})
                    p.validate(self.data)
                    self.assertGreaterEqual(sale_value(fish,s.catch['weight_kg']),1)
        big=self.data.fish['sir_raffishington'];small=self.data.rods['wooden_rod']
        lo,hi=optional_weight_bounds(big,small)
        self.assertLess(lo,hi)
        self.assertLess(sale_value(big,hi/100),sale_value(big,big['weight_min_kg']))

    def test_early_and_repeated_bosses_save_without_skipping_collection_or_farming_rewards(self):
        for region in list(self.data.levels)[:5]:
            with self.subTest(region=region),tempfile.TemporaryDirectory() as directory:
                p=prepared_progress(self.data,region)
                for f in self.data.regional_fish(region):p.discoveries.pop(f['id'],None)
                boss=self.data.fish[self.data.levels[region]['boss_id']]
                saves=SaveManager(Path(directory)/'progress.json',self.data)
                rules=Progression(self.data,p,saves.save)
                self.assertTrue(rules.boss_ready(boss['id'],boss['spot_id'],'day'))
                self.assertTrue(rules.capture_boss(boss['id'],repeat=True))
                self.assertNotIn(region,p.completed_regions)
                self.assertEqual(saves.load().captured_bosses,p.captured_bosses)
                gold=p.gold;unlocks=p.unlocked_regions[:]
                self.assertTrue(rules.capture_boss(boss['id'],repeat=True))
                self.assertEqual(p.discoveries[boss['id']],2)
                self.assertEqual(p.captured_bosses.count(boss['id']),1)
                self.assertEqual(p.gold,gold);self.assertEqual(p.unlocked_regions,unlocks)
                self.assertFalse(rules.capture_boss(boss['id'])) # same award callback is idempotent
                regular=[f for f in self.data.regional_fish(region) if f['kind']=='regular']
                p.discoveries.update({f['id']:1 for f in regular[:-1]})
                self.assertIsNone(rules.complete_region(region))
                p.discoveries[regular[-1]['id']]=1
                expected=list(self.data.levels)[list(self.data.levels).index(region)+1]
                self.assertEqual(rules.complete_region(region),expected)
                self.assertIsNone(rules.complete_region(region))
                self.assertTrue(saves.save(p));self.assertIn(region,saves.load().completed_regions)

    def test_failed_early_and_repeat_awards_roll_back(self):
        p=prepared_progress(self.data)
        p.discoveries.clear()
        rules=Progression(self.data,p,lambda _:False)
        before=copy.deepcopy(p)
        with self.assertRaises(ValueError):rules.capture_boss('ancient_catfish',repeat=True)
        self.assertEqual(p,before)
        rules.save=lambda _:True;rules.capture_boss('ancient_catfish',repeat=True)
        before=copy.deepcopy(p);rules.save=lambda _:False
        with self.assertRaises(ValueError):rules.capture_boss('ancient_catfish',repeat=True)
        self.assertEqual(p,before)


class CatchFlowEngineTests(unittest.TestCase):
    def setUp(self):
        self.directory=tempfile.TemporaryDirectory()
        self.app=GameApp(Config(window_size=(480,270),audio_enabled=False,save_path=Path(self.directory.name)/'progress.json'))
        self.app.progress=prepared_progress(self.app.data)
        self.app.progress.player_x=645
        self.app.states.reset(HarborState(self.app));self.shore=self.app.states.current

    def tearDown(self):self.app.close();self.directory.cleanup()

    def test_marker_is_unknown_and_secret_and_boss_have_separate_skins(self):
        panel=self.app.reeling_panel
        colors={tuple(panel.marker.get_at((x,y))) for x in range(panel.marker.get_width()) for y in range(panel.marker.get_height())}
        self.assertIn((69,51,46,255),colors)
        self.assertTrue(all(c[3]==0 or c[:3]==(69,51,46) for c in colors))
        signatures=[]
        for rarity in ('common','secret','legendary'):
            reel=SimpleNamespace(fish={'rarity':rarity},bar_height=36,bar_y=62,fish_y=62,progress=30,elapsed=.2,ready_remaining=0)
            surface=pygame.Surface((480,270));surface.fill('black')
            panel.draw(surface,reel,position=(40,70));signatures.append(pygame.image.tobytes(surface,'RGB'))
        self.assertEqual(len(set(signatures)),3)

    def test_escape_snaps_once_and_returns_without_a_dialog_or_click(self):
        s=FishingState(self.app,self.shore,'legendary_pier');self.app.states.push(s)
        s.session.state='reeling';s.session.species=self.app.data.fish['anchovy']
        s.session.reel=SimpleNamespace(tick=lambda *_:'escaped')
        with patch.object(self.app.audio,'escape') as snap:
            self.app.states.update(1/60);self.app.render()
            snap.assert_called_once()
            self.assertIs(self.app.states.current,s)
            self.assertFalse(hasattr(s,'menu'))
            s.handle_event(pygame.event.Event(pygame.KEYDOWN,key=pygame.K_SPACE))
            self.app.states.update(.61)
            self.assertIs(self.app.states.current,self.shore)
            self.assertEqual(self.shore.notice,'The fish got away!')
            snap.assert_called_once()

    def test_last_regular_after_early_boss_unlocks_after_discovery(self):
        p=self.app.progress
        Progression(self.app.data,p,self.app.saves.save).capture_boss('ancient_catfish')
        # Model the boss having been caught first, then all but one regular.
        p.completed_regions=[];p.unlocked_regions=['level_01'];p.discoveries.pop('anchovy')
        self.assertTrue(self.app.saves.save(p))
        s=FishingState(self.app,self.shore,'harbor_pier');self.app.states.push(s)
        s.session.state='reeling';s.session.species=self.app.data.fish['anchovy']
        s.session.catch={'fish_id':'anchovy','weight_kg':.2};s.session.catch_probability=.12
        s.session.reel=SimpleNamespace(tick=lambda *_:'caught')
        self.app.states.update(1/60)
        self.assertIs(self.app.states.current,s)
        self.assertEqual(s.unlocked_next,'level_02')
        self.assertIn('level_02',self.app.saves.load().unlocked_regions)
        s.finish()
        self.assertIsInstance(self.app.states.current,RegionUnlockedState)
        popup=self.app.states.current
        s.finish()
        self.assertIs(self.app.states.current,popup)

    def test_boss_award_is_once_per_encounter_and_repeat_does_not_show_false_unlock(self):
        p=self.app.progress
        battle=BossState(self.app,self.shore,'ancient_catfish',catch_probability=.1)
        self.app.states.push(battle);battle.encounter.state='captured'
        battle.award();gold=p.gold;battle.award()
        self.assertEqual(p.gold,gold);self.assertEqual(p.discoveries['ancient_catfish'],1)
        battle.confirm()
        self.app.states.update(2);self.app.states.current.finish()
        self.assertIsInstance(self.app.states.current,RegionUnlockedState)
        self.app.states.pop()
        second=BossState(self.app,self.shore,'ancient_catfish',catch_probability=.1)
        self.app.states.push(second);second.encounter.state='captured';second.award();second.confirm()
        self.app.states.update(2);self.app.states.current.finish()
        self.assertIs(self.app.states.current,self.shore)
        self.assertEqual(p.gold,gold);self.assertEqual(p.discoveries['ancient_catfish'],2)

    def test_completed_abyss_can_be_revisited_for_repeat_fishing(self):
        p=self.app.progress=prepared_progress(self.app.data,'final_boss')
        Progression(self.app.data,p,self.app.saves.save).capture_boss('abyssal_serpent')
        self.app.travel('final_boss')
        self.assertIsInstance(self.app.states.current,AbyssState)
        self.assertTrue(Progression(self.app.data,p,self.app.saves.save).boss_ready('abyssal_serpent','final_arena','night'))


class NewRarityAudioTests(unittest.TestCase):
    def test_bites_landings_and_snap_are_distinct_soft_cached_and_protected(self):
        audio=AudioManager()
        try:
            keys=set(audio.BITE_SOUNDS.values())|set(audio.CATCH_SOUNDS.values())|{'escape_snap'}
            self.assertEqual(len(keys),15)
            signatures=set()
            for key in keys:
                sound=audio.sound(key);samples=array('h',sound.get_raw())
                self.assertGreater(max(abs(v) for v in samples),1000)
                self.assertLess(max(abs(v) for v in samples),.38*32767)
                self.assertEqual(list(samples[:2]),[0,0]);self.assertEqual(list(samples[-2:]),[0,0])
                signatures.add(hashlib.sha256(sound.get_raw()).digest())
            self.assertEqual(len(signatures),15)
            with patch('pygame.mixer.Sound',side_effect=AssertionError('loaded in gameplay')):
                for rarity in audio.CATCH_SOUNDS:audio.bite(rarity);audio.catch(rarity)
                for i in range(2,pygame.mixer.get_num_channels()):pygame.mixer.Channel(i).play(audio.sound('cast'),loops=-1)
                channel=audio.escape()
                self.assertIs(channel.get_sound(),audio.sound('escape_snap'))
        finally:audio.stop();pygame.mixer.quit()


if __name__=='__main__':unittest.main()
