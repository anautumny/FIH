"""Regional rod purchase order, saved transactions and shop feedback."""
import copy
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
from fih.gameplay.economy import Economy
from fih.core.save import Progress
from fih.screens.harbor import HarborState
from fih.screens.economy import EconomyState
from tests.helpers.legendary_fixture import prepared_progress


class RodOrderTests(unittest.TestCase):
    def setUp(self):
        self.directory=tempfile.TemporaryDirectory()
        self.app=GameApp(Config(audio_enabled=False,window_size=(480,270),save_path=Path(self.directory.name)/'progress.json'))

    def tearDown(self):
        self.app.close();self.directory.cleanup()

    def test_each_island_requires_every_earlier_local_shop_rod_even_with_enough_gold(self):
        for region in list(self.app.data.levels)[:5]:
            p=Progress(current_region=region,gold=1000000)
            calls=[]
            service=Economy(self.app.data,p,lambda _:calls.append(True) or True)
            rods=sorted((r for r in self.app.data.rods.values() if r['obtain']=='shop' and r['level_id']==region),key=lambda r:r['tier'])
            for index,rod in enumerate(rods):
                before=copy.deepcopy(p)
                if index:
                    with self.assertRaisesRegex(ValueError,'Buy .* first'):service.buy_rod(rod['id'])
                    self.assertEqual(p,before)
                    self.assertEqual(calls,[])
            total=p.gold
            for rod in rods:
                self.assertIsNone(service.rod_purchase_issue(rod['id']))
                service.buy_rod(rod['id'])
                total-=rod['price_gold']
                self.assertEqual((p.gold,p.equipped_rod),(total,rod['id']))
                self.assertEqual(p.owned_rods.count(rod['id']),1)

    def test_owning_second_tier_does_not_bypass_missing_first_for_a_new_purchase(self):
        p=Progress(current_region='level_02',gold=999999,owned_rods=['wooden_rod','coral_rod'])
        service=Economy(self.app.data,p,lambda _:True)
        before=copy.deepcopy(p)
        with self.assertRaisesRegex(ValueError,'Reef Rod'):service.buy_rod('tidal_rod')
        self.assertEqual(p,before)

    def test_order_is_local_and_previous_island_rods_do_not_unlock_later_local_tiers(self):
        p=Progress(current_region='level_03',gold=999999,
                   owned_rods=['wooden_rod','copper_rod','harbor_master_rod','reef_rod','coral_rod','tidal_rod'])
        service=Economy(self.app.data,p,lambda _:True)
        self.assertIsNone(service.rod_purchase_issue('lunar_rod'))
        with self.assertRaisesRegex(ValueError,'Lunar Rod'):service.buy_rod('eclipse_rod')
        with self.assertRaisesRegex(ValueError,'not sold here'):service.buy_rod('astral_rod')

    def test_legacy_owned_rod_remains_usable_without_repurchase_or_save_migration(self):
        p=Progress(owned_rods=['wooden_rod','harbor_master_rod'],gold=77)
        self.app.saves.save(p)
        loaded=self.app.saves.load()
        service=Economy(self.app.data,loaded,self.app.saves.save)
        service.buy_rod('harbor_master_rod')
        self.assertEqual((loaded.gold,loaded.equipped_rod),(77,'harbor_master_rod'))
        self.assertEqual(loaded.owned_rods,['wooden_rod','harbor_master_rod'])
        self.assertEqual(self.app.saves.load().owned_rods,loaded.owned_rods)

    def test_failed_save_and_insufficient_gold_keep_money_ownership_and_next_unlock(self):
        p=Progress(gold=500)
        service=Economy(self.app.data,p,lambda _:False)
        before=copy.deepcopy(p)
        with self.assertRaisesRegex(ValueError,'could not be saved'):service.buy_rod('copper_rod')
        self.assertEqual(p,before)
        self.assertIn('Copper Rod',service.rod_purchase_issue('harbor_master_rod'))
        service.save=lambda _:True
        cost=self.app.data.rods['copper_rod']['price_gold']
        p.gold=cost-1
        before=copy.deepcopy(p)
        with self.assertRaisesRegex(ValueError,f'Need {cost:,} G'):service.buy_rod('copper_rod')
        self.assertEqual(p,before)

    def test_shop_blocks_keyboard_and_mouse_then_unlocks_next_tier_after_saved_purchase(self):
        p=self.app.progress=prepared_progress(self.app.data,'level_02')
        p.owned_rods=[r for r in p.owned_rods if self.app.data.rods[r]['level_id']!='level_02']
        p.equipped_rod='harbor_master_rod';p.gold=999999
        self.app.states.reset(HarborState(self.app))
        screen=EconomyState(self.app,'rods');self.app.states.push(screen)
        self.assertEqual([r['id'] for r in screen.rows],['reef_rod','coral_rod','tidal_rod'])
        screen.selected=2;screen.refresh_description()
        self.assertTrue(screen.rows[2]['locked'])
        self.assertIn('Reef Rod',screen.rows[2]['description'])
        self.assertFalse(screen.action_items()[0][2])
        before=copy.deepcopy(p)
        self.app.handle_events([pygame.event.Event(pygame.KEYDOWN,key=pygame.K_RETURN)])
        self.assertIn('Reef Rod',screen.notice)
        button=screen.action_buttons()[0][0]
        self.app.handle_events([pygame.event.Event(pygame.MOUSEBUTTONDOWN,button=1,pos=button.center)])
        self.assertIn('Reef Rod',screen.notice)
        self.assertEqual(p,before)
        screen.selected=0;screen.activate()
        self.assertFalse(screen.rows[1]['locked'])
        self.assertTrue(screen.rows[2]['locked'])
        self.assertEqual(self.app.saves.load().equipped_rod,'reef_rod')
        screen.selected=1;screen.activate()
        self.assertFalse(screen.rows[2]['locked'])
        screen.selected=2;screen.activate()
        self.assertEqual(self.app.saves.load().equipped_rod,'tidal_rod')
        self.app.render()


if __name__=='__main__':unittest.main()
