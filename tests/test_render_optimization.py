"""Optimized presentation/water must preserve pixels, resizing and native art."""
import math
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
from fih.config import Config,viewport


class RenderOptimizationTests(unittest.TestCase):
    def setUp(self):
        self.directory=tempfile.TemporaryDirectory()
        self.app=GameApp(Config(audio_enabled=False,window_size=(480,270),save_path=Path(self.directory.name)/'progress.json'))

    def tearDown(self):
        self.app.close();self.directory.cleanup()

    def test_presentation_matches_original_scaling_after_resize_and_cropping(self):
        for size in ((480,270),(1000,600),(1920,1080),(481,271),(320,180),(620,200),(400,400),(1440,810)):
            if size[0]<480 or size[1]<270:
                # The API accepts an undersized initial window; normal resize
                # events enforce the existing minimum instead.
                self.app._present_target=None
                self.app.window=pygame.display.set_mode(size,pygame.RESIZABLE)
            else:
                self.app.handle_events([pygame.event.Event(pygame.VIDEORESIZE,w=size[0],h=size[1])])
            self.app.window.fill((255,0,255))
            self.app.render()
            x,y,width,height=viewport(size)
            expected=pygame.Surface(size).convert();expected.fill((37,39,42))
            expected.blit(pygame.transform.scale(self.app.canvas,(width,height)),(x,y))
            self.assertEqual(pygame.image.tobytes(self.app.window,'RGB'),pygame.image.tobytes(expected,'RGB'),size)

    def test_presentation_reuses_scale_destination_without_modifying_native_canvas(self):
        self.app.render()
        target=self.app._present_target
        native=pygame.image.tobytes(self.app.canvas,'RGB')
        with patch('pygame.transform.scale',wraps=pygame.transform.scale) as scale:
            self.app.render();self.app.render()
        self.assertEqual(scale.call_count,2)
        self.assertTrue(all(call.args[2] is target for call in scale.call_args_list))
        self.assertIs(target.get_parent(),self.app.window)
        self.assertEqual(native,pygame.image.tobytes(self.app.canvas,'RGB'))

    def test_water_mask_matches_pixel_reference_including_world_edges(self):
        for region in self.app.data.levels:
            geometry=self.app.get_world(region).depth.surfaces
            cached=geometry.water_clip
            for camera in (-16,0,geometry.width-460):
                canvas=pygame.Surface((480,280),pygame.SRCALPHA);canvas.fill((129,174,211,117))
                geometry.clip_to_water(canvas,camera)
                for x in range(480):
                    for y in range(280):
                        expected=(129,174,211,117) if geometry.water_at(camera+x,y) else (0,0,0,0)
                        self.assertEqual(tuple(canvas.get_at((x,y))),expected,(region,camera,x,y))
                self.assertIs(geometry.water_clip,cached)

    def test_batched_water_glints_match_original_without_per_pixel_python_queries(self):
        for region in self.app.data.levels:
            world=self.app.get_world(region);art=world.art
            for context in (('spring',0,0),('winter',3,4)):
                for camera in (0,world.camera_for(world.map['walk_bounds'][1])):
                    seconds=733.125
                    expected=pygame.Surface((480,270));expected.fill((32,53,71))
                    overlay=pygame.Surface((480,270),pygame.SRCALPHA)
                    wet,dark=context[1:]
                    color=(156,196,198,42) if dark else (235,221,173,55)
                    for index in range(23):
                        y=world.map['ground_y']+12+index*4
                        x=round(350+math.sin(seconds*.45+index*1.7)*(7+index*.7))
                        length=3+index%4*3
                        tint=(*color[:3],round(color[3]*(1-wet*.18)))
                        for px in range(max(0,x-length),min(480,x+length+1)):
                            if art.water_at(camera+px,y):overlay.set_at((px,y),tint)
                    expected.blit(overlay,(0,0));actual=pygame.Surface((480,270));actual.fill((32,53,71))
                    with patch.object(world.depth.surfaces,'water_at',side_effect=AssertionError('Per-pixel Python water query')):
                        art.draw_water(actual,context,camera,seconds)
                    self.assertEqual(pygame.image.tobytes(actual,'RGB'),pygame.image.tobytes(expected,'RGB'),(region,context,camera))


if __name__=='__main__':unittest.main()
