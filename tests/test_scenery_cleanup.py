"""Physical placement and clipping regressions for curated native scenery."""
import os
from pathlib import Path
import tempfile
import unittest

os.environ['SDL_VIDEODRIVER']='dummy'
os.environ['SDL_AUDIODRIVER']='dummy'
os.environ['PYGAME_HIDE_SUPPORT_PROMPT']='1'
import pygame
from fih.app import GameApp
from fih.core.config import Config
from tests.helpers.environment import footprint


class SceneryCleanupTests(unittest.TestCase):
    def setUp(self):
        self.directory=tempfile.TemporaryDirectory()
        self.app=GameApp(Config(audio_enabled=False,window_size=(480,270),save_path=Path(self.directory.name)/'progress.json'))

    def tearDown(self):
        self.app.close();self.directory.cleanup()

    def test_ground_prop_feet_have_soil_or_deck_support(self):
        details=self.app.assets.json('data/catalogs/island_details.json')
        for region in self.app.data.levels:
            world=self.app.get_world(region);ground=world.map['ground_y']
            for prop in world.map['props']+details[region]:
                image=self.app.assets.image(prop['asset']);left,right,pad=footprint(image)
                if prop['bottom']-pad!=ground:continue
                for x in range(prop['x']+left,prop['x']+right+1):
                    self.assertIn(world.depth.surfaces.top.get(x//16),('land','dock'),prop)

    def test_harbor_lifebuoy_is_mounted_on_existing_railing(self):
        world=self.app.get_world('level_01')
        rails=[p for p in world.map['props'] if 'bamboo_rail' in p['asset']]
        rings=[p for p in self.app.assets.json('data/catalogs/island_details.json')['level_01'] if 'lifebuoy' in p['asset']]
        self.assertTrue(rings)
        for ring in rings:
            image=self.app.assets.image(ring['asset']);mask=pygame.mask.from_surface(image)
            self.assertTrue(any(mask.overlap(pygame.mask.from_surface(other:=self.app.assets.image(rail['asset'])),
                (rail['x']-ring['x'],rail['bottom']-other.get_height()-(ring['bottom']-image.get_height())))
                for rail in rails))

    def test_floaters_meet_waterline_and_buoys_clear_support_columns(self):
        details=self.app.assets.json('data/catalogs/island_details.json')
        for region in self.app.data.levels:
            world=self.app.get_world(region)
            for prop in world.map['props']+details[region]:
                image=self.app.assets.image(prop['asset'])
                if 'buoy_00' in prop['asset']:
                    # Ball is the upper 18 rows; the remaining pixels are its tether.
                    centre=(prop['x']+image.get_width()//2,prop['bottom']-image.get_height()+9)
                    self.assertAlmostEqual(centre[1],193,delta=1)
                    self.assertTrue(world.depth.surfaces.water_at(centre[0],196),prop)
                elif 'lily_00' in prop['asset']:
                    self.assertEqual(prop['bottom'],196)
                    self.assertTrue(world.depth.surfaces.water_at(prop['x']+image.get_width()//2,196),prop)

    def test_submerged_foundations_reach_seabed_without_overpainting_decks(self):
        count=0
        for region in self.app.data.levels:
            world=self.app.get_world(region)
            for prop in world.map['props']:
                if '_foundation_' not in prop['asset']:continue
                count+=1;image=self.app.assets.image(prop['asset']);top=prop['bottom']-image.get_height()
                self.assertEqual(prop['bottom'],270)
                self.assertTrue(any(image.get_at((x,image.get_height()-1)).a for x in range(image.get_width())))
                for x in range(image.get_width()):
                    for y in range(image.get_height()):
                        if image.get_at((x,y)).a:
                            self.assertFalse(world.depth.surfaces.at(world.depth.surfaces.solid,prop['x']+x,top+y),prop)
        self.assertEqual(count,3)

    def test_foam_and_waterfall_ripples_never_cover_terrain_or_piers(self):
        for region in self.app.data.levels:
            world=self.app.get_world(region)
            for camera in (0,world.camera_for(world.map['walk_bounds'][1])):
                image=pygame.Surface((480,270),pygame.SRCALPHA)
                world.depth.draw_reflections(image,camera,0,('spring',0,0))
                for x in range(480):
                    for y in range(190,270):
                        if image.get_at((x,y)).a:
                            self.assertTrue(world.depth.surfaces.water_at(camera+x,y),(region,camera,x,y))

    def test_patag_near_fog_has_no_detached_sky_gradient_triangles(self):
        background=self.app.get_world('level_04').depth.background
        for phase,layers in background.phases.items():
            self.assertGreaterEqual(layers['near'][0].get_bounding_rect().top,140,phase)

    def test_interactive_npc_faces_remain_visible_past_near_props(self):
        for region in self.app.data.levels:
            world=self.app.get_world(region)
            occluders=pygame.Mask(tuple(world.map['world_size']))
            for x,bottom,image in world.props['occluder']+world.art.island_details['occluder']:
                occluders.draw(pygame.mask.from_surface(image),(x,bottom-image.get_height()))
            for npc,frames in world.npcs:
                image=frames[0]
                head=[(x,y) for y in range(19) for x in range(32) if image.get_at((x,y)).a]
                hidden=sum(occluders.get_at((npc['x']-16+x,npc['y']-32+y)) for x,y in head)
                self.assertLess(hidden/max(1,len(head)),.10,(region,npc['id']))


if __name__=='__main__':unittest.main()
