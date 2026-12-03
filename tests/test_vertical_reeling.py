"""Pure logic checks (run without Pygame)."""
import json, random, unittest
from pathlib import Path
from fih.fishing.reeling import Reeling, control_height, progress_loss, panel_position
from fih.bosses.encounter import Encounter
from fih.fishing.rules import roll_bite
ROOT=Path(__file__).resolve().parents[1]
FISH=json.loads((ROOT/'data/catalogs/fish.json').read_text()); RODS=json.loads((ROOT/'data/catalogs/rods.json').read_text()); BOSSES=json.loads((ROOT/'data/catalogs/bosses.json').read_text())
class TestReeling(unittest.TestCase):
    def test_stats(self):
        self.assertGreater(control_height(RODS[-1]),control_height(RODS[0]));self.assertLess(progress_loss(20,RODS[-1]),progress_loss(20,RODS[0]))
    def test_capture_and_escape(self):
        for target,result in ((62,'caught'),(6,'escaped')):
            reel=Reeling(RODS[0],FISH[0],rng=random.Random(2));reel.fish_y=target;reel.target_y=target;reel.change_in=100
            for i in range(1200):
                # For the capture case, a simple feedback controller keeps the bar near a stationary fish.
                held=(reel.bar_y+reel.velocity*.2>target) if result=='caught' else False
                reel.tick(1/60,held)
                if reel.state!='active': break
            self.assertEqual(reel.state,result)
    def test_panel(self):
        for x in (0,220,450):
            for facing in (-1,1):
                a,b,w,h=panel_position((x,100,30,32),facing);self.assertTrue(0<=a<=480-w and 0<=b<=270-h)
    def test_boss_success_and_final_phase(self):
        for b in BOSSES:
            e=Encounter(b)
            for i in range(4):
                e.elapsed=e.duration;e.tick(.01)
                self.assertEqual(e.state,'reel');e.reeling.ready_remaining=0;e.reeling.progress=100;e.reeling.fish_y=e.reeling.bar_y;e.reeling.change_in=100;e.reeling.target_y=e.reeling.fish_y
                e.tick(.01,held=True)
                self.assertEqual(e.resistance,75-25*i)
                if b['id']=='abyssal_serpent' and i==1:self.assertEqual(e.phase,2)
            self.assertEqual(e.state,'captured')
    def test_boss_failed_reel(self):
        e=Encounter(BOSSES[0]);e.elapsed=e.duration;e.tick(.01);e.reeling.ready_remaining=0;e.reeling.progress=.001;e.reeling.fish_y=6;e.reeling.target_y=6;e.reeling.change_in=100;e.reeling.bar_y=100;e.tick(.05)
        self.assertLess(e.line,100);self.assertEqual(e.state,'attack');self.assertEqual(e.resistance,100)
        e.line=1;e.invulnerable=0;e.damage();self.assertEqual(e.state,'escaped')
        e.tick(100,held=True);self.assertEqual(e.state,'escaped')
    def test_data_and_capacity(self):
        self.assertEqual(len(FISH),63);self.assertEqual(len(RODS),16)
        for f in FISH:
            self.assertIn(f['movement_pattern'],('smooth','hover','zigzag','dart','sink'));self.assertGreater(f['swim_speed_px_s'],0)
        rng=random.Random(7)
        for i in range(200):
            bite=roll_bite(FISH,RODS[0],None,'level_01','harbor_pier','day',rng=rng);self.assertLessEqual(bite['weight_kg'],3)
if __name__=='__main__':unittest.main()
