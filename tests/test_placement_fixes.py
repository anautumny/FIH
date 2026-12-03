"""Explicit foreground occlusion, anchored scenery, reflected light and local menu time."""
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
from fih.core.config import Config
from fih.core.save import Progress
from fih.screens.harbor import HarborState
from fih.world.scenery import light_anchor


class PlacementFixTests(unittest.TestCase):
    def setUp(self):
        self.directory=tempfile.TemporaryDirectory()
        self.app=GameApp(Config(audio_enabled=False,window_size=(480,270),save_path=Path(self.directory.name)/'progress.json'))
        self.app.progress=Progress(player_x=645)
        self.app.states.reset(HarborState(self.app))

    def tearDown(self):self.app.close();self.directory.cleanup()

    def test_menu_uses_local_hour_and_cached_scenery_without_touching_game_time(self):
        before=self.app.progress.to_dict()
        background=self.app.menu_background
        with patch('fih.ui.menu_background.datetime') as clock,patch('pygame.image.load',side_effect=AssertionError('Frame load')):
            for hour,phase in ((0,'night'),(5,'night'),(6,'morning'),(11,'morning'),(12,'afternoon'),(16,'afternoon'),(17,'sunset'),(18,'sunset'),(19,'night'),(23,'night')):
                clock.now.return_value.hour=hour
                surface=pygame.Surface((480,270));background.draw(surface)
                self.assertEqual(pygame.image.tobytes(surface,'RGB'),pygame.image.tobytes(background.frames[phase][0],'RGB'))
        self.assertEqual(self.app.progress.to_dict(),before)

    def test_weather_icons_never_reuse_day_or_night_time_icons(self):
        icons=self.app.ui.status_icons
        forbidden={pygame.image.tobytes(im,'RGBA') for im in (icons.sun,icons.moon)}
        for image in icons.weather.values():self.assertNotIn(pygame.image.tobytes(image,'RGBA'),forbidden)
        self.assertEqual(len({pygame.image.tobytes(im,'RGBA') for im in icons.weather.values()}),6)
        calls=[]
        class Trace(pygame.Surface):
            def __init__(self):super().__init__((480,270))
            def blit(self,image,dest,*args,**kwargs):
                calls.append((image,dest));return super().blit(image,dest,*args,**kwargs)
        from fih.world.clock import WorldClock
        from unittest.mock import PropertyMock
        with patch.object(WorldClock,'weather',new_callable=PropertyMock,return_value='clear'):
            self.app.progress.time_minutes=1260
            self.app.states.current.draw_status_hud(Trace())
        self.assertTrue(any(im is icons.weather['clear'] for im,_ in calls))
        self.assertTrue(any(im is icons.moon for im,_ in calls))

    def test_lamps_and_markers_do_not_overlap_and_glows_use_emissive_pixels(self):
        for region in self.app.data.levels:
            world=self.app.get_world(region)
            lamps=[p for p in world.map['props'] if 'lantern_' in p['asset']]
            signs=[p for p in world.map['props'] if 'marker_' in p['asset']]
            for first,second in zip(sorted(p['x'] for p in lamps),sorted(p['x'] for p in lamps)[1:]):self.assertGreaterEqual(second-first,80)
            for lamp in lamps:
                im=self.app.assets.image(lamp['asset']);mask=pygame.mask.from_surface(im)
                anchor=light_anchor(im,lamp['x'],lamp['bottom'])
                self.assertTrue(any(abs(x-anchor[0])<.1 and abs(y-anchor[1])<.1 for x,y,color in world.art.glows))
                for sign in signs:
                    other=self.app.assets.image(sign['asset'])
                    offset=(sign['x']-lamp['x'],sign['bottom']-other.get_height()-(lamp['bottom']-im.get_height()))
                    self.assertIsNone(mask.overlap(pygame.mask.from_surface(other),offset))

    def test_waterfalls_are_behind_bridge_and_animation_leaves_rock_unchanged(self):
        world=self.app.get_world('level_04')
        for prop in world.map['props']:
            if 'waterfall' not in prop['asset']:continue
            self.assertEqual((prop['layer'],prop['bottom']),('landscape',270))
            image=self.app.assets.image(prop['asset'])
            self.assertEqual(image.get_size(),(96,164))
            frames,_=world.depth.animations[image]
            for frame in frames:
                for x in range(96):
                    for y in range(164):
                        before=image.get_at((x,y));after=frame.get_at((x,y))
                        if before!=after:
                            self.assertTrue(before.a and before.g>before.r+35 and before.b>before.r+45)

    def test_near_lamp_covers_actor_while_counters_stay_in_separate_lane(self):
        world=self.app.world
        prop=next(p for p in world.map['props'] if 'lantern_' in p['asset'])
        image=self.app.assets.image(prop['asset']);row=image.get_height()-6
        px=next(x for x in range(image.get_width()) if image.get_at((x,row)).a==255)
        x=prop['x']+px;camera=world.camera_for(x)
        class Actor:
            def draw(self,surface,camera):pygame.draw.rect(surface,(255,0,255),(x-camera-15,144,30,32))
        surface=pygame.Surface((480,270));world.draw(surface,0,camera,Actor())
        self.assertEqual(surface.get_at((x-camera,170))[:3],image.get_at((px,row))[:3])
        self.assertTrue(any(surface.get_at((sx,155))[:3]==(255,0,255) for sx in range(x-camera-15,x-camera+15)))

    def test_night_light_reflections_are_visible_only_on_water(self):
        for region in list(self.app.data.levels)[:5]:
            world=self.app.get_world(region);camera=world.camera_for(world.map['walk_bounds'][1]-40)
            day=pygame.Surface((480,270));day.fill((30,55,70));night=day.copy()
            world.depth.draw_reflections(day,camera,0,('spring',0,0),lights=True)
            world.depth.draw_reflections(night,camera,0,('spring',0,4),lights=True)
            differences=0
            for x in range(480):
                for y in range(190,240):
                    if day.get_at((x,y))!=night.get_at((x,y)):
                        differences+=1
                        self.assertTrue(world.depth.surfaces.water_at(camera+x,y))
            self.assertGreater(differences,40,region)


if __name__=='__main__':unittest.main()
