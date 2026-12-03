"""Boss inventory stacks, legacy recovery, sale protection and held visuals."""
import copy
import json
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

os.environ['SDL_VIDEODRIVER']='dummy';os.environ['SDL_AUDIODRIVER']='dummy';os.environ['PYGAME_HIDE_SUPPORT_PROMPT']='1'
import pygame
from fih.app import GameApp
from fih.core.config import Config
from fih.gameplay.economy import Economy
from fih.gameplay.progression import Progression
from fih.core.save import Progress
from fih.screens.harbor import HarborState
from fih.screens.fish_inventory import FishInventoryState
from fih.screens.economy import EconomyState
from tests.helpers.legendary_fixture import prepared_progress


class BossInventoryTests(unittest.TestCase):
    def setUp(self):
        self.directory=tempfile.TemporaryDirectory()
        self.app=GameApp(Config(audio_enabled=False,window_size=(480,270),save_path=Path(self.directory.name)/'progress.json'))
        self.p=self.app.progress=prepared_progress(self.app.data)
        self.app.states.reset(HarborState(self.app));self.shore=self.app.states.current
        self.rules=Progression(self.app.data,self.p,self.app.saves.save)

    def tearDown(self):self.app.close();self.directory.cleanup()

    def test_first_repeat_and_failed_awards_preserve_one_stack_and_one_reward(self):
        self.rules.capture_boss('ancient_catfish',repeat=True)
        catch=self.p.inventory_fish[0];gold=self.p.gold
        self.assertEqual(catch,{'fish_id':'ancient_catfish','weight_kg':30,'quantity':1})
        catch['favorite']=True
        self.rules.capture_boss('ancient_catfish',repeat=True)
        self.assertIs(self.p.inventory_fish[0],catch)
        self.assertEqual((len(self.p.inventory_fish),catch['quantity'],self.p.gold),(1,2,gold))
        self.assertTrue(catch['favorite'])
        self.rules.save=lambda _:False;before=copy.deepcopy(self.p)
        with self.assertRaises(ValueError):self.rules.capture_boss('ancient_catfish',repeat=True)
        self.assertEqual(self.p,before);self.assertIs(self.p.inventory_fish[0],catch)
        self.assertEqual(self.app.saves.load().inventory_fish[0]['quantity'],2)

    def test_legacy_trophies_recover_on_load_without_rewriting_or_duplicating(self):
        p=prepared_progress(self.app.data,'level_03')
        p.discoveries['ancient_catfish']=3
        p.inventory_fish=[{'fish_id':'sardine','weight_kg':.2,'favorite':True}]
        raw=p.to_dict();raw.pop('boss_inventory_version')
        original=json.dumps(raw).encode();self.app.config.save_path.write_bytes(original)
        loaded=self.app.saves.load()
        self.assertEqual(self.app.config.save_path.read_bytes(),original)
        trophies=[c for c in loaded.inventory_fish if c['fish_id'] in p.captured_bosses]
        self.assertEqual(len(trophies),2)
        self.assertEqual(next(c['quantity'] for c in trophies if c['fish_id']=='ancient_catfish'),3)
        self.assertTrue(loaded.inventory_fish[0]['favorite'])
        self.assertTrue(self.app.saves.save(loaded))
        self.assertEqual(self.app.saves.load().inventory_fish,loaded.inventory_fish)
        self.assertEqual(loaded.boss_inventory_version,1)

    def test_full_legacy_bags_keep_every_fish_when_trophies_are_recovered(self):
        p=prepared_progress(self.app.data,'level_02')
        p.inventory_fish=[{'fish_id':'sardine','weight_kg':.2} for _ in range(30)]
        raw=p.to_dict();raw.pop('boss_inventory_version')
        loaded=Progress.from_dict(raw,self.app.data)
        self.assertEqual(len(loaded.inventory_fish),31)
        self.assertEqual(loaded.inventory_fish[:30],p.inventory_fish)
        self.assertEqual(loaded.inventory_fish[-1]['fish_id'],'ancient_catfish')
        loaded.validate(self.app.data)

    def test_bulk_and_single_sales_cannot_remove_a_boss_trophy(self):
        self.rules.capture_boss('ancient_catfish')
        trophy=self.p.inventory_fish[0]
        self.p.inventory_fish.extend([{'fish_id':'sardine','weight_kg':.2}, {'fish_id':'anchovy','weight_kg':.2,'favorite':True}])
        service=Economy(self.app.data,self.p,self.app.saves.save);quote=service.sell_quote()
        self.assertEqual((quote.count,quote.protected_count,quote.trophy_count),(1,2,1))
        with self.assertRaisesRegex(ValueError,'cannot be sold'):service.sell(0)
        service.sell_all(quote)
        self.assertEqual(len(self.p.inventory_fish),2);self.assertIs(self.p.inventory_fish[0],trophy)
        self.assertIn('ancient_catfish',self.p.captured_bosses)
        self.p.inventory_fish[:]=[trophy]
        with self.assertRaisesRegex(ValueError,'trophies are kept'):service.sell_quote()
        shop=EconomyState(self.app,'sell')
        self.assertFalse(shop.action_items()[0][2]);self.assertFalse(shop.action_items()[1][2])
        shop.draw(self.app.canvas)

    def test_boss_can_be_favorited_held_and_displayed_in_inventory_and_hotbar(self):
        self.rules.capture_boss('ancient_catfish',repeat=True)
        self.rules.capture_boss('ancient_catfish',repeat=True)
        self.shore.refresh_hotbar();inventory=FishInventoryState(self.app,self.shore)
        self.app.states.push(inventory);inventory.toggle_favorite();catch=self.p.inventory_fish[0]
        with patch.object(self.app.ui,'label',wraps=self.app.ui.label) as labels:self.app.render()
        shown=[call.args[1] for call in labels.call_args_list]
        self.assertIn('Ancient Catfish x2',shown);self.assertTrue(any('Trophy' in str(s) for s in shown))
        inventory.hold_selected();self.assertIs(self.shore.held_catch,catch)
        self.assertEqual(self.shore.player.held_fish_id,'ancient_catfish')
        self.assertFalse(self.shore.using_rod);self.app.render()
        self.assertTrue(self.app.saves.load().inventory_fish[0]['favorite'])

    def test_invalid_trophy_stacks_and_unearned_boss_items_are_rejected(self):
        self.rules.capture_boss('ancient_catfish')
        original=copy.deepcopy(self.p)
        for quantity in (0,True,1.5,3):
            self.p.inventory_fish[0]['quantity']=quantity
            with self.assertRaises(ValueError):self.p.validate(self.app.data)
        self.p=copy.deepcopy(original);self.p.inventory_fish.append(copy.deepcopy(self.p.inventory_fish[0]))
        with self.assertRaises(ValueError):self.p.validate(self.app.data)
        bad=Progress(inventory_fish=[{'fish_id':'ancient_catfish','weight_kg':30}])
        with self.assertRaises(ValueError):bad.validate(self.app.data)


if __name__=='__main__':unittest.main()
