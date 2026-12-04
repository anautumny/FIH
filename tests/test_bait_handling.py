"""Selective bait aids are temporary, paid once, and useful for real catches."""
from copy import deepcopy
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
from fih.core.assets import AssetManager
from fih.core.config import Config
from fih.core.data import GameData
from fih.fishing.rules import baited_rod
from fih.fishing.reeling import control_height, progress_loss, movement_factor
from fih.fishing.session import FishingSession
from fih.gameplay.economy import Economy
from fih.screens.abyss import AbyssState
from fih.screens.harbor import HarborState
from fih.screens.fishing import FishingState
from fih.screens.boss import BossState
from fih.screens.economy import EconomyState
from fih.screens.bag import BagState
from tests.helpers.legendary_fixture import prepared_progress


class BaitHandlingTests(unittest.TestCase):
    def setUp(self):
        self.directory=tempfile.TemporaryDirectory()
        self.app=GameApp(Config(audio_enabled=False,window_size=(480,270),
                                save_path=Path(self.directory.name)/'progress.json'))
        self.data=self.app.data
        self.app.progress=prepared_progress(self.data)
        self.app.states.reset(HarborState(self.app))

    def tearDown(self):
        self.app.close()
        self.directory.cleanup()

    def test_specialists_have_distinct_roles_and_prices_and_basic_bait_stays_cheap(self):
        baits=self.data.baits
        self.assertEqual(len(baits),14)
        self.assertEqual([baits[key]['price_gold'] for key in ('worm','rice_grain','insect','minnow')],[5,6,20,35])
        for key in ('worm','rice_grain','insect','minnow','squid','mystic_bait'):
            self.assertFalse(baits[key].get('resilience_bonus_pct',0))
            self.assertFalse(baits[key].get('control_bonus_pct',0))
        resilience=[baits[key] for key in ('seaweed','caddis_larva','deep_chum')]
        self.assertEqual([b['resilience_bonus_pct'] for b in resilience],[8,15,25])
        self.assertTrue(all(a['price_gold']<b['price_gold'] for a,b in zip(resilience,resilience[1:])))
        self.assertEqual(baits['deep_chum']['price_gold'],max(b['price_gold'] for b in baits.values()))
        self.assertGreater(baits['glow_worm']['control_bonus_pct'],baits['bread']['control_bonus_pct'])

    def test_effects_protect_progress_and_line_without_mutating_or_upgrading_rod_capacity(self):
        rod=self.data.rods['abyssal_rod']
        before=deepcopy(rod)
        effective=baited_rod(rod,self.data.baits['deep_chum'])
        self.assertEqual(rod,before)
        self.assertEqual(effective['max_kg'],rod['max_kg'])
        self.assertEqual(effective['luck_pct'],rod['luck_pct'])
        self.assertEqual(effective['resilience_pct'],rod['resilience_pct']+25)
        self.assertAlmostEqual(progress_loss(20,effective),20*(1-effective['resilience_pct']/100))
        self.assertLess(movement_factor(effective,self.data.fish['abyssal_serpent']),
                        movement_factor(rod,self.data.fish['abyssal_serpent']))
        self.assertEqual(control_height(effective),control_height(rod))
        controlled=baited_rod(rod,self.data.baits['glow_worm'])
        self.assertGreater(control_height(controlled),control_height(rod))
        self.assertEqual(controlled['resilience_pct'],rod['resilience_pct'])
        self.assertIs(baited_rod(rod,self.data.baits['worm']),rod)

    def test_last_bait_keeps_its_effect_for_that_catch_and_not_the_next_cast(self):
        p=self.app.progress
        p.equipped_bait='seaweed';p.bait_quantities={'seaweed':1}
        session=FishingSession(self.data,p,'harbor_pier','day')
        session.state='shaking';session.shake.hits=session.shake.required
        with patch.object(session.rng,'random',return_value=.99):
            self.assertEqual(session.tick(.01,False,'day'),'bite')
        self.assertIsNone(p.equipped_bait)
        self.assertTrue(session.hook())
        self.assertGreater(session.reel.rod['resilience_pct'],session.rod['resilience_pct'])
        next_cast=FishingSession(self.data,p,'harbor_pier','day')
        self.assertIs(next_cast.reeling_rod,next_cast.rod)
        self.assertEqual(p.bait_quantities['seaweed'],0)

    def test_one_bait_supports_entire_boss_encounter_including_after_its_stock_runs_out(self):
        p=self.app.progress=prepared_progress(self.data,'final_boss')
        p.equipped_bait='deep_chum';p.bait_quantities={'deep_chum':1}
        self.app.states.reset(AbyssState(self.app))
        shore=self.app.states.current
        state=FishingState(self.app,shore,'final_arena')
        self.app.states.push(state)
        state.session.state='shaking';state.session.shake.hits=state.session.shake.required
        with patch.object(state.session.rng,'random',return_value=0):
            self.app.states.update(.01)
        self.assertEqual(state.session.species['id'],'abyssal_serpent')
        self.assertEqual(p.bait_quantities['deep_chum'],0)
        self.assertIsNone(p.equipped_bait)
        self.app.handle_events([pygame.event.Event(pygame.KEYDOWN,key=pygame.K_SPACE)])
        fight=self.app.states.current
        self.assertIsInstance(fight,BossState)
        effective=fight.encounter.rod
        base=self.data.rods[p.equipped_rod]
        self.assertGreater(effective['resilience_pct'],base['resilience_pct'])
        fight.encounter.damage()
        self.assertAlmostEqual(100-fight.encounter.line,self.data.bosses['abyssal_serpent']['base_damage']*(1-(base['resilience_pct']+25)/100))
        for _ in range(3):
            fight.encounter.elapsed=fight.encounter.duration
            fight.encounter.tick(.01)
            self.assertIs(fight.encounter.reeling.rod,effective)
            fight.encounter.reeling.ready_remaining=0
            fight.encounter.reeling.progress=100
            fight.encounter.reeling.target_y=fight.encounter.reeling.fish_y
            fight.encounter.reeling.change_in=100
            fight.encounter.tick(.001)
        self.assertEqual(p.bait_quantities['deep_chum'],0)
        self.assertEqual(self.data.rods[p.equipped_rod],base)

    def test_bought_aids_and_descriptions_survive_save_and_load(self):
        p=self.app.progress=prepared_progress(self.data,'level_05');p.gold=10000
        self.app.states.reset(HarborState(self.app))
        service=Economy(self.data,p,self.app.saves.save)
        service.buy_bait('crab_meat',5);service.equip_bait('crab_meat')
        loaded=self.app.saves.load()
        self.assertEqual(loaded.gold,10000-5*self.data.baits['crab_meat']['price_gold'])
        self.assertEqual(loaded.bait_quantities['crab_meat'],5)
        shop=EconomyState(self.app,'bait')
        row=next(row for row in shop.rows if row['id']=='crab_meat')
        self.assertIn('Resilience: +6 points',row['description'])
        self.assertIn('Control: +4 points',row['description'])
        bag=BagState(self.app);bag.switch_tab('bait')
        self.assertIn('Resilience: +6 points',bag.rows[0]['description'])
        self.app.states.push(shop)
        self.app.render()

    def test_corrupt_handling_bonuses_are_rejected(self):
        assets=AssetManager()
        original=assets.json
        source=original('data/catalogs/baits.json')
        for key,value in (('resilience_bonus_pct',-1),('resilience_bonus_pct',50),
                          ('control_bonus_pct',True),('control_bonus_pct',1.5)):
            baits=deepcopy(source);baits[0][key]=value
            with patch.object(assets,'json',side_effect=lambda path: baits if path=='data/catalogs/baits.json' else original(path)):
                with self.assertRaisesRegex(ValueError,'handling bonus'):
                    GameData(assets)
