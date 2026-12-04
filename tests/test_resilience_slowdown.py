"""Resilience measurably slows real movement, including saturated boss bursts."""
from copy import deepcopy
import random
import unittest

from fih.fishing.reeling import Reeling, resilience_factor
from fih.fishing.rules import baited_rod


class ResilienceSlowdownTests(unittest.TestCase):
    def burst(self, rod):
        fish={'rarity':'legendary','difficulty':10,'movement_pattern':'dart','swim_speed_px_s':300}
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
            self.assertAlmostEqual(distance/samples[0],resilience_factor(rod),places=6)
            self.assertLessEqual(velocity,130*resilience_factor(rod))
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
        self.assertGreater(resilience_factor(effective),0)
