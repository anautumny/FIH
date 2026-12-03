"""New bait stock/preferences and secrets with fixed, non-boostable odds."""
import json
import os
from pathlib import Path
import random
import tempfile
import unittest

os.environ['SDL_VIDEODRIVER']='dummy'
os.environ['SDL_AUDIODRIVER']='dummy'
os.environ['PYGAME_HIDE_SUPPORT_PROMPT']='1'
import pygame
from fih.fishing.rules import SECRET_BITE_CHANCE,secret_bite_chance,preference_multiplier,boss_bite_chance
from fih.app import GameApp
from fih.core.config import Config
from fih.gameplay.economy import Economy
from fih.fishing.session import FishingSession
from fih.screens.index import FishIndexState
from tests.helpers.legendary_fixture import prepared_progress

NEW_BAITS=('rice_grain','crab_meat','seaweed','sand_flea','caddis_larva','deep_chum')


class BaitExpansionTests(unittest.TestCase):
    def setUp(self):
        self.directory=tempfile.TemporaryDirectory()
        self.app=GameApp(Config(audio_enabled=False,window_size=(480,270),save_path=Path(self.directory.name)/'progress.json'))
        self.app.progress=prepared_progress(self.app.data,'level_01')
        self.data=self.app.data

    def tearDown(self):
        self.app.close();self.directory.cleanup()

    def test_six_new_baits_are_distinct_native_assets_with_local_fish_preferences(self):
        self.assertEqual(len(self.data.baits),14)
        original=self.app.assets.json('tests/fixtures/baits_original.json')
        for bait in original:
            for key, value in bait.items():
                if key != 'price_gold':
                    self.assertEqual(self.data.baits[bait['id']][key], value)
        signatures=set()
        for id in NEW_BAITS:
            bait=self.data.baits[id];image=self.app.assets.image(bait['sprite'])
            self.assertEqual(image.get_size(),(16,16))
            self.assertEqual(set(pygame.image.tobytes(image,'RGBA')[3::4]),{0,255})
            signatures.add(pygame.image.tobytes(image,'RGBA'))
            attracted=[f for f in self.data.fish.values() if f['preferred_bait']==id]
            self.assertTrue(attracted)
            for fish in attracted:
                self.assertEqual(fish['kind'],'regular');self.assertTrue(fish.get('expansion'))
                level=list(self.data.levels).index(fish['level_id'])+1
                self.assertLessEqual(bait['available_from_level'],level)
                self.assertEqual(preference_multiplier(fish,bait),3)
        self.assertEqual(len(signatures),6)

    def test_new_baits_follow_shop_unlocks_and_persist_equipping(self):
        for id in NEW_BAITS:
            bait=self.data.baits[id]
            p=self.app.progress=prepared_progress(self.data,'level_01');p.gold=1000
            service=Economy(self.data,p,self.app.saves.save)
            if bait['available_from_level']>1:
                self.assertIn('Unavailable',service.bait_purchase_issue(id))
            region=f"level_{bait['available_from_level']:02}"
            p=self.app.progress=prepared_progress(self.data,region);p.gold=1000
            service=Economy(self.data,p,self.app.saves.save)
            service.buy_bait(id);service.equip_bait(id)
            loaded=self.app.saves.load()
            self.assertEqual(loaded.equipped_bait,id);self.assertEqual(loaded.bait_quantities[id],1)
            self.assertEqual(loaded.gold,1000-bait['price_gold'])

    def test_no_rod_bait_season_time_weather_or_pity_can_boost_a_secret(self):
        for fish in (f for f in self.data.fish.values() if f['kind']=='secret'):
            self.assertTrue(all(fish[key]=='any' for key in ('preferred_bait','preferred_season','preferred_time','preferred_weather')))
            for rod in self.data.rods.values():
                for bait in (None,*self.data.baits.values()):
                    for time,season,weather in (('day','spring','clear'),('night','winter','thunder'),('night','autumn','fog')):
                        self.assertEqual(secret_bite_chance(fish,rod,bait,time=time,season=season,weather=weather),SECRET_BITE_CHANCE)
                        self.assertEqual(preference_multiplier(fish,bait,time,season,weather),1)

    def test_secret_chance_is_absolute_even_when_boss_is_available(self):
        class FixedRoll(random.Random):
            def __init__(self,value):super().__init__(12);self.value=value
            def random(self):return self.value
        for spot in ('harbor_pier','legendary_pier'):
            for bait in (None,'worm','rice_grain','mystic_bait'):
                p=self.app.progress=prepared_progress(self.data,'level_01')
                p.duplicate_streak=100;p.equipped_bait=bait;p.bait_quantities={bait:1} if bait else {}
                session=FishingSession(self.data,p,spot,'day')
                boss_probability=(boss_bite_chance(session.boss,session.rod,session.bait,
                    time='day',season=session.clock.season,weather=session.clock.weather) if spot=='legendary_pier' else 0)
                session.rng=FixedRoll(boss_probability+SECRET_BITE_CHANCE/2)
                session.state='shaking';session.shake.hits=session.shake.required
                self.assertEqual(session.tick(.001,False,'day'),'bite')
                self.assertEqual(session.species['kind'],'secret')
                self.assertEqual(session.catch_probability,.0012)
                p.discoveries[session.species['id']]=1
                index=FishIndexState(self.app)
                row=next(row for row in index.rows if row['id']==session.species['id'])
                for preference in ('bait','season','time','weather'):
                    self.assertIn(f'Preferred {preference}: Any',row['description'])
                self.assertIn('Fixed bite chance: 0.12%',row['description'])


if __name__=='__main__':unittest.main()
