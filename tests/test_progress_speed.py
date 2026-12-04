"""Rod bonuses offset fish penalties in the actual catch-progress calculation."""
from copy import deepcopy
import unittest
from unittest.mock import patch

from fih.core.assets import AssetManager
from fih.core.data import GameData
from fih.fishing.reeling import Reeling, net_progress_speed, progress_gain
from fih.fishing.rules import baited_rod


class ProgressSpeedTests(unittest.TestCase):
    def test_fifteen_points_offset_sixty_five_to_fifty_in_real_progress(self):
        fish={'difficulty':9,'resilience_pct':0,'progress_speed_penalty_pct':65}
        rod={'control_pct':65,'resilience_pct':55,'progress_speed_bonus_pct':15}
        self.assertEqual(net_progress_speed(fish,rod),-50)
        reel=Reeling(rod,fish,ready_remaining=0)
        reel.tick(.05,False)
        self.assertAlmostEqual(reel.progress-30,(24-.9*9)*.5*.05)
        self.assertGreater(progress_gain(fish,rod),progress_gain(fish))
        self.assertEqual(fish['progress_speed_penalty_pct'],65)

    def test_bonus_can_cancel_a_penalty_and_help_an_unpenalized_fish(self):
        rod={'progress_speed_bonus_pct':15}
        self.assertEqual(net_progress_speed({'progress_speed_penalty_pct':15},rod),0)
        self.assertEqual(net_progress_speed({'progress_speed_penalty_pct':0},rod),15)
        self.assertAlmostEqual(progress_gain({'difficulty':1},rod),23.1*1.15)
        self.assertGreater(progress_gain({'progress_speed_penalty_pct':90},rod),0)

    def test_bait_preserves_the_rod_bonus_without_changing_base_equipment(self):
        data=GameData(AssetManager())
        rod=data.rods['ancient_rod']
        original=deepcopy(rod)
        self.assertEqual(rod['progress_speed_bonus_pct'],15)
        for bait in data.baits.values():
            effective=baited_rod(rod,bait)
            self.assertEqual(effective['progress_speed_bonus_pct'],15)
        self.assertEqual(rod,original)

    def test_rod_upgrade_bonuses_are_gradual_and_catalog_rejects_invalid_values(self):
        assets=AssetManager()
        original=assets.json
        rods=original('data/catalogs/rods.json')
        bonuses=[rod['progress_speed_bonus_pct'] for rod in rods]
        self.assertEqual(bonuses[0],0)
        self.assertLessEqual(bonuses[-1],25)
        self.assertTrue(all(0<b-a<=4 for a,b in zip(bonuses,bonuses[1:])))
        for invalid in (-1,31,True,None,'15'):
            changed=deepcopy(rods)
            changed[0]['progress_speed_bonus_pct']=invalid
            with patch.object(assets,'json',side_effect=lambda path: changed if path=='data/catalogs/rods.json' else original(path)):
                with self.assertRaisesRegex(ValueError,'Invalid rod progress-speed bonus'):
                    GameData(assets)
