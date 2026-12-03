"""Attack variety, stable telegraphs and reachable randomized safe zones."""
import json
from pathlib import Path
import random
import unittest

from fih.bosses.encounter import Encounter, danger, nearest_cell

BOSSES = json.loads((Path(__file__).resolve().parents[1] / 'data/catalogs/bosses.json').read_text())


class BossRandomnessTests(unittest.TestCase):
    def encounter(self, index, seed=7):
        return Encounter(BOSSES[index], rng=random.Random(seed))

    def test_every_boss_has_visible_variation_between_encounters(self):
        for index, boss in enumerate(BOSSES):
            snapshots = set()
            for seed in range(24):
                encounter = self.encounter(index, seed)
                snapshots.add(tuple((encounter.pattern_at(t), tuple(encounter.hazards(t)))
                                    for t in (.2, 1., 1.8, 2.6, 3.4, 4.2)))
            self.assertGreater(len(snapshots), 4, boss['id'])

    def test_sampling_and_collision_share_stable_plan_without_rerolling(self):
        for index in range(len(BOSSES)):
            encounter = self.encounter(index)
            plan = encounter.attack_plan
            state = encounter.rng.getstate()
            for t in (.1, .9, 1.7, 2.6, 3.5, 4.4):
                first = encounter.hazards(t)
                self.assertEqual(first, encounter.hazards(t))
                for x, y in ((20, 20), (200, 50), (410, 95)):
                    self.assertEqual(encounter.is_dangerous(t, x, y, True),
                                     danger(encounter.pattern_at(t), t, encounter.round,
                                            x, y, True, encounter.phase, plan))
            self.assertIs(encounter.attack_plan, plan)
            self.assertEqual(encounter.rng.getstate(), state)

    def test_grid_starts_at_hook_and_follows_adjacent_tiles(self):
        for seed in range(100):
            encounter = self.encounter(1, seed)
            cells = encounter.attack_plan.safe_cells
            self.assertEqual(cells[0], nearest_cell(encounter.x, encounter.y))
            for a, b in zip(cells, cells[1:]):
                self.assertEqual(abs(a % 4 - b % 4) + abs(a // 4 - b // 4), 1)
                # From the previous center, reaching inside the next safe tile
                # takes at most 55px, within the 0.85s warning at 105px/s.
                required = 55 if a // 4 == b // 4 else 19
                self.assertLess(required, .85 * 105)

    def test_serpent_grid_warning_reanchors_after_other_attacks(self):
        for seed in range(24):
            encounter = self.encounter(5, seed)
            encounter.resistance = 50
            beat = encounter.attack_plan.patterns.index('grid')
            encounter.elapsed = beat * 1.6
            encounter.x, encounter.y = 420, 95
            encounter.tick(.01)
            safe = next(p for kind, p in encounter.hazards() if kind == 'safe')
            self.assertTrue(safe[0] <= encounter.x < safe[0] + safe[2])
            self.assertTrue(safe[1] <= encounter.y < safe[1] + safe[3])
            self.assertFalse(encounter.is_dangerous(encounter.elapsed, encounter.x, encounter.y, False))

    def test_random_charge_and_electric_warnings_match_active_attack(self):
        for seed in range(24):
            shark = self.encounter(4, seed)
            eel = self.encounter(3, seed)
            self.assertTrue(all(a != b for a, b in zip(shark.attack_plan.charge_lanes,
                                                     shark.attack_plan.charge_lanes[1:])))
            rules = eel.attack_plan.electric_rules
            self.assertTrue(all(len(set(rules[i:i+3])) > 1 for i in range(2)))
            for beat in range(3):
                warning = shark.hazards(beat * 1.6 + .1)[0]
                active = shark.hazards(beat * 1.6 + 1.)[0]
                self.assertEqual((warning[0], active[0]), ('warn_rect', 'charge_rect'))
                self.assertEqual(warning[1], active[1])
                x, y, _, _ = active[1]
                self.assertFalse(shark.is_dangerous(beat * 1.6 + .1, x+10, y+10, False))
                self.assertTrue(shark.is_dangerous(beat * 1.6 + 1., x+10, y+10, False))
                warning = eel.hazards(beat * 1.6 + .1)[0][0]
                active = eel.hazards(beat * 1.6 + 1.)[0][0]
                self.assertEqual(warning, 'warn_' + active)

    def test_serpent_order_varies_and_preserves_both_phases(self):
        encounter = self.encounter(5)
        first = []
        for turn in range(40):
            encounter.round = turn
            first.append(encounter.pattern)
        self.assertEqual(set(first), {'rain', 'pulse'})
        self.assertTrue(all(len(set(first[i:i+3])) > 1 for i in range(38)))
        encounter.resistance = 50
        orders = []
        for turn in range(40, 80):
            encounter.round = turn
            order = encounter.attack_plan.patterns
            self.assertEqual(set(order), {'electric', 'charge', 'grid'})
            if orders:
                self.assertNotEqual(order, orders[-1])
                self.assertNotEqual(order[0], orders[-1][-1])
            orders.append(order)
        self.assertGreater(len(set(orders)), 3)

    def test_seeded_replay_is_independent_of_global_fish_rng(self):
        global_state = random.getstate()
        a, b = self.encounter(5, 85), self.encounter(5, 85)
        for turn in range(12):
            for encounter in (a, b):
                encounter.round = turn
                encounter.resistance = 50 if turn >= 6 else 100
            self.assertEqual(a.attack_plan, b.attack_plan)
            self.assertEqual(a.hazards(.9), b.hazards(.9))
        self.assertEqual(random.getstate(), global_state)


if __name__ == '__main__':
    unittest.main()
