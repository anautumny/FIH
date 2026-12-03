"""Variable fish values, larger regional collections and genuinely optional secrets."""
import copy
import json
import os
from pathlib import Path
import random
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

os.environ['SDL_VIDEODRIVER']='dummy';os.environ['SDL_AUDIODRIVER']='dummy';os.environ['PYGAME_HIDE_SUPPORT_PROMPT']='1'
import pygame
from fih.fishing.rules import sale_value,bite_distribution,boss_bite_chance,secret_bite_chance
from fih.app import GameApp
from fih.core.config import Config
from fih.gameplay.economy import Economy
from fih.fishing.session import FishingSession
from fih.gameplay.progression import Progression
from fih.core.save import Progress
from fih.screens.bag import BagState
from fih.screens.economy import EconomyState
from fih.screens.index import FishIndexState
from fih.screens.fishing import FishingState
from fih.screens.harbor import HarborState
from fih.screens.overlays import CreditsState
from tests.helpers.legendary_fixture import prepared_progress


class FishExpansionTests(unittest.TestCase):
    def setUp(self):
        self.directory=tempfile.TemporaryDirectory()
        self.app=GameApp(Config(audio_enabled=False,window_size=(480,270),save_path=Path(self.directory.name)/'progress.json'))
        self.app.progress=Progress(player_x=645,weather_seed=733)
        self.app.states.reset(HarborState(self.app))
        self.data=self.app.data

    def tearDown(self):self.app.close();self.directory.cleanup()

    def test_regional_catalogs_grow_and_species_are_unique(self):
        regions=list(self.data.levels)[:5]
        self.assertEqual([len(self.data.regional_fish(r)) for r in regions],[9,10,11,12,13])
        self.assertEqual([sum(f['kind']=='regular' for f in self.data.regional_fish(r)) for r in regions],[8,9,10,11,12])
        self.assertEqual(len(self.data.indexed_fish),56)
        self.assertEqual(len(self.data.fish),63)
        self.assertEqual(len({f['name'] for f in self.data.fish.values()}),63)
        for region in regions:
            self.assertEqual(sum(f['kind']=='secret' and f['level_id']==region for f in self.data.fish.values()),1)

    def test_prices_vary_monotonically_with_kg_without_shop_rerolls(self):
        anchovy=self.data.fish['anchovy']
        self.assertEqual([sale_value(anchovy,kg) for kg in (.1,.2,.3)],[18,25,32])
        for fish in self.data.fish.values():
            if not fish['sellable']:continue
            lo,hi=fish['weight_min_kg'],fish['weight_max_kg'];mid=(lo+hi)/2
            values=[sale_value(fish,weight) for weight in (lo,mid,hi)]
            self.assertLess(values[0],values[1],fish['id']);self.assertLess(values[1],values[2],fish['id'])
            self.assertEqual(len({sale_value(fish,mid) for _ in range(20)}),1)
        self.assertRaises(ValueError,sale_value,anchovy,-.1)
        self.assertRaises(ValueError,sale_value,anchovy,10**500)
        self.assertRaises(ValueError,sale_value,anchovy,float('nan'))
        self.assertRaises(ValueError,sale_value,self.data.fish['ancient_catfish'],30)

    def test_sale_preview_matches_actual_proceeds_and_survives_reload(self):
        p=self.app.progress;p.inventory_fish=[{'fish_id':'anchovy','weight_kg':.1},{'fish_id':'anchovy','weight_kg':.3}]
        p.discoveries={'anchovy':2};self.assertTrue(self.app.saves.save(p))
        screen=EconomyState(self.app,'sell')
        self.assertIn('18 G',screen.rows[0]['status']);self.assertIn('32 G',screen.rows[1]['status'])
        loaded=self.app.saves.load()
        Economy(self.data,loaded,self.app.saves.save).sell()
        self.assertEqual(loaded.gold,50);self.assertEqual(loaded.discoveries,{'anchovy':2})

    def test_secret_odds_are_separate_from_pity_and_rarer_than_bosses(self):
        for secret in (f for f in self.data.fish.values() if f['kind']=='secret'):
            region='level_01' if secret.get('global_catch') else secret['level_id']
            spot='harbor_pier' if secret.get('global_catch') else secret['spot_id']
            boss=self.data.fish[self.data.levels[region]['boss_id']]
            rod=self.data.rods[boss['required_rod_id']];bait=self.data.baits['mystic_bait']
            chance=secret_bite_chance(secret,rod,bait,time=secret['preferred_time'],season=secret['preferred_season'],weather=secret['preferred_weather'])
            self.assertEqual(chance,.0012)
            self.assertLess(chance,boss_bite_chance(boss,rod))
            for streak in (0,10,100):
                pairs=bite_distribution(self.data.fish.values(),rod,bait,region,spot,'day',(),streak)
                self.assertTrue(pairs)
                self.assertNotIn(secret['id'],{f['id'] for f,_ in pairs})

    def test_secret_uses_normal_vertical_reel_and_enters_index_only_after_catch(self):
        class AlwaysSecret(random.Random):
            def random(self):return 0.0
        p=self.app.progress;p.duplicate_streak=9;p.equipped_bait='worm';p.bait_quantities={'worm':1}
        session=FishingSession(self.data,p,'harbor_pier','day',AlwaysSecret(5))
        session.state='shaking';session.shake.hits=session.shake.required
        self.assertEqual(session.tick(.01,False,'day'),'bite')
        self.assertEqual(session.species['kind'],'secret')
        self.assertLessEqual(session.catch['weight_kg'],session.rod['max_kg'])
        self.assertTrue(session.hook());self.assertEqual(session.state,'reeling')
        session.reel=SimpleNamespace(tick=lambda dt,held:'caught')
        self.assertEqual(session.tick(.01,False,'day'),'caught')
        self.assertEqual(p.duplicate_streak,9)
        self.assertEqual(len(p.inventory_fish),1)
        self.assertFalse(p.captured_bosses);self.assertEqual(p.unlocked_regions,['level_01'])
        index=FishIndexState(self.app)
        self.assertIn(session.species['id'],{row['id'] for row in index.rows})
        self.assertIn('0/9 discovered',index.notice)
        self.assertIn('Optional',next(row['status'] for row in index.rows if row['id']==session.species['id']))
        self.assertTrue(self.app.saves.save(p));loaded=self.app.saves.load()
        self.assertEqual(loaded.discoveries[session.species['id']],1)
        shop=EconomyState(self.app,'bait')
        self.assertFalse(any(session.species['name'] in row['description'] for row in shop.rows))

    def test_island_completion_requires_all_expanded_fish_but_boss_can_be_early(self):
        p=self.app.progress;p.owned_rods.append('harbor_master_rod');p.equipped_rod='harbor_master_rod'
        p.discoveries={f['id']:1 for f in self.data.original_regional_fish('level_01') if f['kind']=='regular'}
        rules=Progression(self.data,p,self.app.saves.save)
        self.assertTrue(rules.boss_ready('ancient_catfish','legendary_pier','day'))
        self.assertTrue(rules.capture_boss('ancient_catfish'))
        self.assertNotIn('level_02',p.unlocked_regions)
        p.discoveries.update({f['id']:1 for f in self.data.regional_fish('level_01') if f['kind']=='regular'})
        self.assertTrue(rules.boss_ready('ancient_catfish','legendary_pier','day'))
        self.assertEqual(rules.complete_region('level_01'),'level_02')
        self.assertTrue(self.app.saves.save(p))
        self.assertIn('level_02',p.unlocked_regions);self.assertNotIn('matt_tilapia',p.discoveries)

    def test_completed_legacy_save_keeps_unlocks_without_faking_new_discoveries(self):
        p=Progress(current_region='level_02',owned_rods=['wooden_rod','harbor_master_rod'],equipped_rod='harbor_master_rod',
            discoveries={f['id']:1 for f in self.data.original_regional_fish('level_01')},
            completed_regions=['level_01'],captured_bosses=['ancient_catfish'],unlocked_regions=['level_01','level_02'])
        raw=p.to_dict();self.app.config.save_path.write_text(json.dumps(raw),encoding='utf-8')
        loaded=self.app.saves.load();self.assertIsNotNone(loaded,self.app.saves.error)
        self.assertEqual(loaded.unlocked_regions,p.unlocked_regions)
        self.assertNotIn('mullet',loaded.discoveries)
        self.assertTrue(self.app.saves.save(loaded));self.assertEqual(self.app.saves.load().to_dict(),raw)

    def test_bag_and_index_panels_buttons_and_footers_have_clear_gaps(self):
        for screen in (BagState(self.app),FishIndexState(self.app)):
            self.assertTrue(screen.COMPACT_ROWS)
            self.assertTrue(screen.detail_panel_rect.contains(screen.detail_rect))
            for rect,label,action,enabled in screen.action_buttons():
                self.assertGreaterEqual(rect.top,screen.detail_panel_rect.bottom+6)
                self.assertLessEqual(rect.bottom,screen.FOOTER_RECT.top-4)
                self.assertLessEqual(self.app.ui.small.size(label)[0],rect.width-12)
            self.app.states.push(screen);self.app.render();self.app.states.pop()

    def test_credits_show_raffishing_and_all_four_full_names(self):
        credits=CreditsState(self.app);text='\n'.join(credits.content.lines)
        for name in ('RAFFISHING','Matt Daniel Delotavo','Gerald Orillo','Raffy Ramos','Karl John Troy Cuello'):
            self.assertIn(name,text)

    def test_all_new_sprites_are_native_transparent_distinct_and_use_original_palette(self):
        originals=self.app.assets.json('tests/fixtures/fish_original.json')
        palette=set()
        for f in originals:
            image=self.app.assets.image(f['sprite'])
            palette.update(tuple(image.get_at((x,y)))[:3] for x in range(32) for y in range(16) if image.get_at((x,y)).a)
        signatures=set()
        for fish in self.data.fish.values():
            if not fish.get('expansion'):continue
            image=self.app.assets.image(fish['sprite']);self.assertEqual(image.get_size(),(32,16))
            raw=pygame.image.tobytes(image,'RGBA');self.assertEqual(set(raw[3::4]),{0,255})
            self.assertTrue(pygame.Rect(1,0,30,16).contains(image.get_bounding_rect()))
            self.assertTrue(all(tuple(image.get_at((x,y)))[:3] in palette for x in range(32) for y in range(16) if image.get_at((x,y)).a))
            signatures.add(raw)
        self.assertEqual(len(signatures),32)


if __name__=='__main__':unittest.main()
