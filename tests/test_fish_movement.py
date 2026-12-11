"""Unpredictable but bounded motion, reproducible seeds and fair steering."""
import json
from pathlib import Path
import random
import unittest

from fih.fishing.reeling import Reeling

ROOT = Path(__file__).resolve().parents[1]
RODS = {r['id']: r for r in json.loads((ROOT/'data/catalogs/rods.json').read_text())}
FISH = {f['id']: f for f in json.loads((ROOT/'data/catalogs/fish.json').read_text())}


class FishMovementTests(unittest.TestCase):
    def sample(self, seed, pattern='dart'):
        fish = dict(FISH['mackerel'], difficulty=8, movement_pattern=pattern, resilience_pct=90)
        reel = Reeling(RODS['harbor_master_rod'], fish, rng=random.Random(seed), ready_remaining=0)
        trace, modes, tempos = [], set(), set()
        for frame in range(7200):
            before = reel.fish_y
            turn = reel.change_in <= 1/120
            reel.tick(1/120, reel.bar_y + reel.velocity*.18 > reel.fish_y)
            self.assertTrue(6 <= reel.fish_y <= 118)
            self.assertLessEqual(abs(reel.fish_y - before), 130/120 + .001)
            reel.progress = 50
            modes.add(reel.movement_mode)
            if turn:
                tempos.add(round(reel.change_in, 2))
            if frame % 30 == 0:
                trace.append(round(reel.fish_y, 3))
        return trace, modes, tempos

    def test_repeated_casts_change_trajectory_speed_and_pacing(self):
        for pattern in ('smooth', 'hover', 'sink', 'dart', 'zigzag'):
            first, modes, tempos = self.sample(17, pattern)
            second, _, _ = self.sample(18, pattern)
            self.assertNotEqual(first, second, pattern)
            self.assertGreaterEqual(len(modes), 4, pattern)
            self.assertGreater(len(tempos), 8, pattern)
            self.assertEqual(first, self.sample(17, pattern)[0])

    def test_early_fish_remain_catchable_with_active_steering(self):
        for seed in range(20):
            reel = Reeling(RODS['wooden_rod'], FISH['sardine'], rng=random.Random(seed))
            for _ in range(120*30):
                reel.tick(1/120, reel.bar_y + reel.velocity*.18 > reel.fish_y)
                if reel.state != 'active':
                    break
            self.assertEqual(reel.state, 'caught', seed)

    def test_common_fish_swim_visibly_at_the_start_even_with_upgraded_rods(self):
        for rod_id in ('wooden_rod', 'copper_rod', 'leviathan_rod'):
            for fish_id in ('sardine', 'anchovy'):
                for seed in range(12):
                    with self.subTest(rod=rod_id, fish=fish_id, seed=seed):
                        reel = Reeling(RODS[rod_id], FISH[fish_id], rng=random.Random(seed), ready_remaining=0)
                        positions = [reel.fish_y]
                        for _ in range(120):
                            reel.tick(1 / 120, reel.bar_y + reel.velocity * .18 > reel.fish_y)
                            positions.append(reel.fish_y)
                        self.assertGreaterEqual(max(positions) - min(positions), 6)

    def test_boss_control_zone_is_tighter_without_removing_rod_upgrades(self):
        fish = dict(FISH['abyssal_serpent'], boss_encounter=True)
        boss = Reeling(RODS['abyssal_rod'], fish)
        ordinary = Reeling(RODS['abyssal_rod'], dict(fish, boss_encounter=False))
        upgraded = Reeling(RODS['leviathan_rod'], fish)
        self.assertLess(boss.bar_height, ordinary.bar_height)
        self.assertGreater(upgraded.bar_height, boss.bar_height)
