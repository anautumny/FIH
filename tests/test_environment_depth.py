"""Surface placement, layered rendering, native art and gameplay-boundary regressions."""
import json
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

os.environ['SDL_VIDEODRIVER']='dummy'
os.environ['SDL_AUDIODRIVER']='dummy'
os.environ['PYGAME_HIDE_SUPPORT_PROMPT']='1'
import pygame

from fih.app import GameApp
from fih.core.config import Config,ROOT
from fih.core.save import Progress
from fih.screens.harbor import HarborState
from tests.helpers.environment import natural,footprint,INVARIANTS


class EnvironmentDepthTests(unittest.TestCase):
    def setUp(self):
        self.directory=tempfile.TemporaryDirectory()
        self.app=GameApp(Config(audio_enabled=False,window_size=(480,270),save_path=Path(self.directory.name)/'progress.json'))
        self.app.progress=Progress(player_x=645)
        self.app.states.reset(HarborState(self.app))

    def tearDown(self):
        self.app.close();self.directory.cleanup()

    def test_all_regions_preserve_walkway_npcs_spawn_and_exact_fishing_zones(self):
        for region in self.app.data.levels:
            world=self.app.get_world(region)
            original=self.app.assets.json('tests/fixtures/maps/'+Path(self.app.data.levels[region]['map']).name)
            for key in INVARIANTS:self.assertEqual(world.map.get(key),original.get(key),(region,key))
            if region!='final_boss':
                for x in range(*world.map['walk_bounds']):
                    self.assertIn(world.depth.surfaces.top.get(x//16),('land','dock'))
            else:
                self.assertEqual(world.depth.surfaces.top.get(world.map['spawn'][0]//16),'dock')

    def test_plants_and_shore_rocks_root_in_soil_and_boats_have_no_support_below(self):
        details=self.app.assets.json('data/catalogs/island_details.json')
        for region in self.app.data.levels:
            world=self.app.get_world(region)
            for prop in world.map['props']+details[region]:
                image=self.app.assets.image(prop['asset'])
                if natural(prop['asset']) and prop['bottom']<210:
                    self.assertEqual(prop['bottom']-footprint(image)[2],world.map['ground_y'],prop)
                    self.assertTrue(world.depth.surfaces.rooted(prop['x'],image),prop)
                if 'boat_' in prop['asset']:
                    self.assertEqual(prop['bottom'],world.map['ground_y']+28)
                    for tile in world.map['tiles']:
                        if 'support_' in tile['asset']:
                            self.assertFalse(tile['x']<prop['x']+image.get_width() and tile['x']+16>prop['x'])

    def test_masks_resolve_water_beside_supports_and_keep_soil_details_off_docks(self):
        for region in list(self.app.data.levels)[:5]:
            world=self.app.get_world(region);depth=world.depth;s=depth.surfaces
            for x,image in depth.chunks:
                for py in range(image.get_height()):
                    for px in range(image.get_width()):
                        if image.get_at((px,py)).a:self.assertTrue(s.land_at(x+px,s.ground+py))
            for x,image in depth.edges:
                for py in range(image.get_height()):
                    for px in range(image.get_width()):
                        if image.get_at((px,py)).a:self.assertTrue(s.soil_at(x+px))
            for x in depth.supports:
                self.assertTrue(s.water_at(x,205) or s.water_at(x+15,205))

    def test_parallax_preserves_celestial_sky_and_moves_distant_layers_more_slowly(self):
        for region in self.app.data.levels:
            bg=self.app.get_world(region).depth.background
            self.assertTrue(0<bg.factors['far']<bg.factors['mid']<bg.factors['near']<1)
            for phase,layers in bg.phases.items():
                self.assertTrue(all(image.get_size()==(480,270) for pair in layers.values() for image in pair))
                for name in ('far','mid','near'):
                    self.assertEqual(pygame.image.tobytes(layers[name][0],'RGBA')[3::4],
                                     pygame.image.tobytes(bg.phases['morning'][name][0],'RGBA')[3::4])
            # With no clock blend, a sky point above all scenery stays fixed
            # while native landscape pixels change under camera motion.
            a,b=pygame.Surface((480,270)),pygame.Surface((480,270))
            bg.draw(a,0,'morning',0);bg.draw(b,160,'morning',0)
            self.assertEqual(a.get_at((366,45)),b.get_at((366,45)))
            self.assertNotEqual(pygame.image.tobytes(a,'RGB'),pygame.image.tobytes(b,'RGB'))

    def test_environment_animation_keeps_root_pixels_and_never_reloads_while_walking(self):
        for region in self.app.data.levels:
            world=self.app.get_world(region)
            for original,(frames,waterfall) in world.depth.animations.items():
                self.assertTrue(all(frame.get_size()==original.get_size() for frame in frames))
                if not waterfall:
                    y=original.get_height()-2
                    expected=pygame.image.tobytes(original.subsurface((0,y,original.get_width(),2)),'RGBA')
                    for frame in frames:self.assertEqual(pygame.image.tobytes(frame.subsurface((0,y,frame.get_width(),2)),'RGBA'),expected)
            canvas=pygame.Surface((480,270))
            world.draw(canvas,0,clock=self.app.states.current.time)
            with patch('pygame.image.load',side_effect=AssertionError('Frame image load')), \
                 patch('pygame.transform.flip',side_effect=AssertionError('Frame sprite flip')):
                world.draw(canvas,.5,camera=100,clock=self.app.states.current.time)

    def test_daytime_sun_and_clouds_are_complete_before_mountain_occlusion(self):
        reference=self.app.get_world('level_02').depth.background
        for region in list(self.app.data.levels)[:5]:
            background=self.app.get_world(region).depth.background
            for phase in ('morning','afternoon','sunset'):
                sky=background.phases[phase]['sky'][0]
                # The native shared sun has 696 pixels; the flattened Patag
                # sunset source exposes only 236, producing the reported shard.
                self.assertEqual(sum(sky.get_at((x,y))[:3]==(244,211,154)
                                     for y in range(130) for x in range(480)),696,(region,phase))
                clouds=background.phases[phase]['clouds'][0]
                self.assertEqual(pygame.image.tobytes(clouds,'RGBA')[3::4],
                                 pygame.image.tobytes(reference.phases[phase]['clouds'][0],'RGBA')[3::4],(region,phase))

    def test_sky_has_no_fixed_terrain_shards_below_celestial_objects(self):
        for region in list(self.app.data.levels)[:5]:
            for phase,layers in self.app.get_world(region).depth.background.phases.items():
                sky=layers['sky'][0]
                for y in range(130,270):
                    self.assertEqual(len({tuple(sky.get_at((x,y))) for x in range(480)}),1,(region,phase,y))

    def test_mountains_have_solid_hidden_bases_when_scrolled_apart(self):
        for region in list(self.app.data.levels)[:5]:
            for phase,layers in self.app.get_world(region).depth.background.phases.items():
                for name in ('far','mid'):
                    image=layers[name][0]
                    for x in range(480):
                        seen=False
                        for y in range(270):
                            opaque=bool(image.get_at((x,y)).a)
                            if seen:self.assertTrue(opaque,(region,phase,name,x,y))
                            seen|=opaque


if __name__=='__main__':unittest.main()
