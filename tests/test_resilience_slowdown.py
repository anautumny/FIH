"""Resilience measurably slows real movement, including saturated boss bursts."""
from copy import deepcopy
import random
import unittest
from unittest.mock import patch

from fih.fishing.reeling import Reeling, resilience_factor, turn_frequency_factor, TRACK_HEIGHT
from fih.fishing.rules import baited_rod
from fih.bosses.encounter import Encounter
from fih.core.assets import AssetManager
from fih.core.data import GameData


class ResilienceSlowdownTests(unittest.TestCase):
    def burst(self, rod, fish_resilience=0):
        fish={'rarity':'legendary','difficulty':10,'movement_pattern':'dart','swim_speed_px_s':300,
              'resilience_pct':fish_resilience}
        reel=Reeling(rod,fish,rng=random.Random(5),ready_remaining=0,fish_y=6,
                     target_y=118,change_in=100,speed_multiplier=1.55)
        reel.tick(.1,False)
        return reel.fish_y-6,reel.fish_velocity

    def test_higher_rod_resilience_slows_actual_capped_bursts_proportionally(self):
        samples=[]
        for value in (0,30,60,90):
            rod={'resilience_pct':value,'control_pct':40}
            distance,velocity=self.burst(rod)
            samples.append(distance)
            self.assertAlmostEqual(distance/samples[0],resilience_factor(rod,{}),places=6)
            self.assertLessEqual(velocity,130*resilience_factor(rod,{}))
        self.assertTrue(all(a>b for a,b in zip(samples,samples[1:])))
        self.assertLess(samples[-1],samples[0]*.4)

    def test_resilience_bait_reduces_real_burst_motion_and_preserves_base_stats(self):
        rod={'resilience_pct':55,'control_pct':65,'max_kg':2500}
        before=deepcopy(rod)
        effective=baited_rod(rod,{'resilience_bonus_pct':25})
        base=self.burst(rod)
        helped=self.burst(effective)
        self.assertAlmostEqual(helped[0]/base[0],.75,places=6)
        self.assertAlmostEqual(helped[1]/base[1],.75,places=6)
        self.assertEqual(rod,before)
        self.assertEqual(effective['max_kg'],2500)
        self.assertGreater(resilience_factor(effective,{}),0)

    def test_resilient_fish_resist_calming_but_equipment_still_slows_real_motion(self):
        rod={'resilience_pct':55,'control_pct':65}
        helped=baited_rod(rod,{'resilience_bonus_pct':25})
        samples=[]
        for fish_resilience in (10,40,70,90):
            fish={'rarity':'legendary','resilience_pct':fish_resilience}
            unassisted=self.burst(dict(rod,resilience_pct=0),fish_resilience)[0]
            base=self.burst(rod,fish_resilience)[0]
            baited=self.burst(helped,fish_resilience)[0]
            self.assertLess(baited,base)
            self.assertLess(base,unassisted)
            self.assertGreaterEqual(baited/unassisted,.35)
            samples.append((baited,turn_frequency_factor(helped,fish)))
        self.assertTrue(all(a[0]<b[0] and a[1]<b[1] for a,b in zip(samples,samples[1:])))

    def test_control_follows_rod_and_bait_without_filling_the_track(self):
        data=GameData(AssetManager())
        heights=[]
        for rod in data.rods.values():
            boss={'boss_encounter':True}
            normal=Reeling(rod,boss).bar_height
            combined=baited_rod(rod,data.baits['glow_worm'])
            self.assertEqual(combined['control_pct'],rod['control_pct']+12)
            baited=Reeling(combined,boss).bar_height
            heights.append(normal)
            self.assertGreater(baited,normal)
            self.assertLess(baited,TRACK_HEIGHT/3)
            self.assertEqual(Reeling(baited_rod(rod,data.baits['deep_chum']),boss).bar_height,normal)
        self.assertTrue(all(a<b for a,b in zip(heights,heights[1:])))
        self.assertLessEqual(Reeling({'control_pct':100,'resilience_pct':90},{}).bar_height,TRACK_HEIGHT*.34)

    def test_every_boss_uses_its_resilience_and_starts_each_reel_at_twenty(self):
        data=GameData(AssetManager())
        for boss in data.bosses.values():
            for resistance in (100,25):
                rod=data.rods[boss['required_rod_id']]
                combined=baited_rod(rod,data.baits['glow_worm'])
                encounter=Encounter(boss,resistance=resistance,rod=combined)
                encounter.elapsed=encounter.duration
                encounter.tick(.01)
                self.assertEqual(encounter.reeling.progress,20)
                self.assertEqual(encounter.reeling.fish['resilience_pct'],data.fish[boss['id']]['resilience_pct'])
                self.assertEqual(encounter.reeling.rod['control_pct'],rod['control_pct']+12)

    def test_catalog_rejects_invalid_and_mismatched_fish_resilience(self):
        assets=AssetManager()
        original=assets.json
        for invalid in (-1,91,True,'55',None):
            fish=deepcopy(original('data/catalogs/fish.json'))
            fish[0]['resilience_pct']=invalid
            with patch.object(assets,'json',side_effect=lambda path: fish if path=='data/catalogs/fish.json' else original(path)):
                with self.assertRaisesRegex(ValueError,'Invalid fish resilience'):
                    GameData(assets)
        bosses=deepcopy(original('data/catalogs/bosses.json'))
        bosses[0]['resilience_pct']+=1
        with patch.object(assets,'json',side_effect=lambda path: bosses if path=='data/catalogs/bosses.json' else original(path)):
            with self.assertRaisesRegex(ValueError,'Boss resilience differs'):
                GameData(assets)
