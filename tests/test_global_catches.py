"""Global secret/trash catches are rare, persistent and optional on every island."""
import copy
import os
from pathlib import Path
import tempfile
from types import SimpleNamespace
import unittest

os.environ['SDL_VIDEODRIVER']='dummy';os.environ['SDL_AUDIODRIVER']='dummy';os.environ['PYGAME_HIDE_SUPPORT_PROMPT']='1'
from fih.app import GameApp
from fih.core.config import Config
from fih.gameplay.economy import Economy
from fih.fishing.session import FishingSession
from fih.gameplay.progression import Progression
from fih.core.save import Progress
from fih.screens.index import FishIndexState
from tests.helpers.legendary_fixture import prepared_progress
from tests.helpers.global_catch_fixture import prepare_optional_roll

GLOBAL_IDS=('cennejay_ray','brep_ni_raffy')


class GlobalCatchTests(unittest.TestCase):
    def setUp(self):
        self.directory=tempfile.TemporaryDirectory()
        self.app=GameApp(Config(audio_enabled=False,window_size=(480,270),save_path=Path(self.directory.name)/'progress.json'))
        self.data=self.app.data

    def tearDown(self):self.app.close();self.directory.cleanup()

    def test_both_are_eligible_at_every_legal_fishing_spot_on_all_six_regions(self):
        for region,level in self.data.levels.items():
            for zone in self.app.assets.json(level['map'])['fishing_zones']:
                p=prepared_progress(self.data,region)
                session=FishingSession(self.data,p,zone['id'],'night' if region=='final_boss' else 'day')
                chances={f['id']:chance for f,chance in session.optional_distribution}
                self.assertEqual(chances['cennejay_ray'],.0012)
                self.assertEqual(chances['brep_ni_raffy'],.005)
                self.assertAlmostEqual(sum(chances.values()),session.optional_probability)
                self.assertNotIn('cennejay_ray',{f['id'] for f in self.data.indexed_fish})
                self.assertNotIn('brep_ni_raffy',{f['id'] for f in self.data.indexed_fish})

    def test_fixed_rolls_select_both_kinds_with_and_without_boss_and_preserve_bait_rules(self):
        for region in self.data.levels:
            for id,chance in zip(GLOBAL_IDS,(.0012,.005)):
                p=prepared_progress(self.data,region)
                p.equipped_bait='worm';p.bait_quantities={'worm':1};p.duplicate_streak=100
                spot=self.app.assets.json(self.data.levels[region]['map'])['fishing_zones'][-1]['id']
                period='night' if region=='final_boss' else 'day'
                session=FishingSession(self.data,p,spot,period)
                before=copy.deepcopy(p.to_dict());prepare_optional_roll(session,id,period)
                self.assertEqual(session.tick(.001,False,period),'bite')
                self.assertEqual(session.catch['fish_id'],id)
                self.assertEqual(session.catch_probability,chance)
                self.assertLessEqual(session.catch['weight_kg'],session.rod['max_kg'])
                self.assertIsNone(p.equipped_bait);self.assertEqual(p.bait_quantities['worm'],0)
                self.assertTrue(session.hook());self.assertEqual(session.state,'reeling')
                session.reel=SimpleNamespace(tick=lambda dt,held:'caught')
                self.assertEqual(session.tick(.001,False,period),'caught')
                self.assertIsNone(session.tick(1,False,period))
                self.assertEqual(p.duplicate_streak,100)
                self.assertEqual(p.completed_regions,before['completed_regions'])
                self.assertEqual(p.captured_bosses,before['captured_bosses'])
                self.assertEqual(len(p.inventory_fish),1)
                self.assertTrue(self.app.saves.save(p))
                self.assertEqual(self.app.saves.load().discoveries[id],1)

    def test_optional_index_entries_stay_hidden_until_caught_and_do_not_change_totals(self):
        p=self.app.progress=prepared_progress(self.data,'level_05')
        index=FishIndexState(self.app)
        self.assertTrue(set(GLOBAL_IDS).isdisjoint(row['id'] for row in index.rows))
        p.discoveries.update({id:1 for id in GLOBAL_IDS})
        for region in p.unlocked_regions:
            index.region=region;index.rebuild()
            rows={row['id']:row for row in index.rows}
            for id in GLOBAL_IDS:
                self.assertIn('Optional',rows[id]['status'])
                self.assertIn('not required for island progress',rows[id]['description'])
                self.assertIn('Spot: Any island / any spot',rows[id]['description'])
            self.assertIn(f"/{len(self.data.regional_fish(region))} discovered",index.notice)
        self.assertEqual(len(self.data.indexed_fish),56)
        self.assertNotIn('final_boss',p.unlocked_regions)

    def test_sell_and_reload_keep_global_discoveries_and_trash_uses_a_bag_slot(self):
        p=self.app.progress=Progress(player_x=645,duplicate_streak=7)
        for id in GLOBAL_IDS:
            session=FishingSession(self.data,p,'harbor_pier','day')
            prepare_optional_roll(session,id,'day');session.tick(.001,False,'day');session.hook()
            session.reel=SimpleNamespace(tick=lambda dt,held:'caught');session.tick(.001,False,'day')
        self.assertEqual(len(p.inventory_fish),2)
        before=dict(p.discoveries);Economy(self.data,p,self.app.saves.save).sell()
        loaded=self.app.saves.load();self.assertEqual(loaded.discoveries,before)
        self.assertFalse(loaded.inventory_fish);self.assertGreater(loaded.gold,0)
        self.assertEqual(loaded.duplicate_streak,7)
        p.inventory_fish=[{'fish_id':'brep_ni_raffy','weight_kg':.2} for _ in range(30)]
        self.assertRaisesRegex(ValueError,'full',FishingSession,self.data,p,'harbor_pier','day')

    def test_boss_unlock_needs_neither_global_catch(self):
        p=prepared_progress(self.data)
        self.assertTrue(set(GLOBAL_IDS).isdisjoint(p.discoveries))
        rules=Progression(self.data,p,self.app.saves.save)
        self.assertTrue(rules.boss_ready('ancient_catfish','legendary_pier','day'))
        self.assertTrue(rules.capture_boss('ancient_catfish'))
        self.assertIn('level_02',p.unlocked_regions)
        self.assertTrue(set(GLOBAL_IDS).isdisjoint(p.discoveries))


if __name__=='__main__':unittest.main()
