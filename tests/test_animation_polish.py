"""Cosmetic motion: anchors, cached transforms, pause and gameplay isolation."""
import copy
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

os.environ['SDL_VIDEODRIVER']='dummy';os.environ['SDL_AUDIODRIVER']='dummy';os.environ['PYGAME_HIDE_SUPPORT_PROMPT']='1'
import pygame
from fih.app import GameApp
from fih.core.config import Config
from fih.fishing.session import FishingSession
from fih.world.motion import cast_flight,line_points
from fih.core.save import Progress
from fih.screens.harbor import HarborState
from fih.screens.fishing import FishingState
from fih.screens.boss import BossState
from fih.screens.overlays import PauseState
from tests.helpers.fishing_pilot import shake_input
from tests.helpers.legendary_fixture import prepared_progress


class AnimationPolishTests(unittest.TestCase):
    def setUp(self):
        self.directory=tempfile.TemporaryDirectory()
        self.app=GameApp(Config(audio_enabled=False,window_size=(480,270),save_path=Path(self.directory.name)/'progress.json'))
        self.app.progress=Progress(player_x=645,weather_seed=733)
        self.app.states.reset(HarborState(self.app));self.shore=self.app.states.current

    def tearDown(self):self.app.close();self.directory.cleanup()

    def press(self,key):self.app.handle_events([pygame.event.Event(pygame.KEYDOWN,key=key)])

    def fishing(self):
        self.press(pygame.K_f);state=self.app.states.current;state.session.rng.seed(2);return state

    def reel(self):
        state=self.fishing()
        for _ in range(2000):
            shake_input(self.app);self.app.states.update(1/120)
            if state.session.state=='bite':break
        self.assertEqual(state.session.state,'bite');self.press(pygame.K_SPACE)
        return state

    def test_shared_rod_cache_has_crisp_mirrored_rotations_and_correct_tip(self):
        rod=self.app.data.rods['wooden_rod'];visual=self.app.assets.rod_visual(rod)
        self.assertIs(visual,self.shore.player.rod_visual)
        self.assertIs(visual,self.app.assets.rod_visual(rod))
        for angle in (-140,-93,-7,0,36,72):
            right=visual.attachment((200,150),angle,1);left=visual.attachment((200,150),angle,-1)
            self.assertEqual(right[2][0]+left[2][0],400)
            self.assertEqual(right[2][1],left[2][1])
            self.assertTrue(set(pygame.image.tobytes(right[0],'RGBA')[3::4])<={0,255})

    def test_cast_uses_inbetween_rotations_and_flight_without_changing_duration(self):
        state=self.fishing();player=self.shore.player
        images=set()
        for frame in range(23):
            player.action_time=frame/60
            images.add(id(player.fishing_attachment(self.shore.camera)[0]))
        self.assertGreater(len(images),10)
        self.assertEqual(cast_flight((20,30),(80,90),0),pygame.Vector2(20,30))
        self.assertEqual(cast_flight((20,30),(80,90),1),pygame.Vector2(80,90))
        self.assertLess(cast_flight((20,30),(80,90),.5).y,60)
        rect=player.screen_rect(self.shore.camera)
        state.session.timer=state.session.CAST_SECONDS*.2
        self.assertIsNone(state.bobber_position(rect,(0,0)))
        state.session.timer=state.session.CAST_SECONDS
        self.assertEqual(state.bobber_position(rect,(0,0)),state.water_target(rect))
        session=FishingSession(self.app.data,Progress(),'harbor_pier','day')
        session.tick(FishingSession.CAST_SECONDS-.001,False,'day');self.assertEqual(session.state,'casting')
        session.tick(.001,False,'day');self.assertEqual(session.state,'shaking')
        self.assertEqual(line_points((20,30),(80,90),4)[0],(20,30))
        self.assertEqual(line_points((20,30),(80,90),4)[-1],(80,90))

    def test_ready_pose_and_animation_clocks_pause_with_the_game(self):
        state=self.reel();player=self.shore.player
        for _ in range(24):self.app.states.update(1/60)
        self.assertTrue(player.reeling_ready);self.assertEqual(player.frame_index,0)
        self.assertEqual(player.reeling_time,0)
        self.assertEqual((state.session.reel.fish_y,state.session.reel.bar_y),(62,62))
        before=(player.elapsed,player.action_time,player.reeling_time,state.session.reel.ready_remaining)
        self.press(pygame.K_ESCAPE);self.assertIsInstance(self.app.states.current,PauseState)
        self.app.states.update(5)
        self.assertEqual(before,(player.elapsed,player.action_time,player.reeling_time,state.session.reel.ready_remaining))
        self.press(pygame.K_ESCAPE)
        for _ in range(48):self.app.states.update(1/60)
        self.assertFalse(player.reeling_ready);self.assertGreater(player.reeling_time,0)

    def test_render_does_not_consume_rng_change_physics_or_build_transforms(self):
        state=self.reel()
        for _ in range(78):self.app.states.update(1/60)
        self.app.render()
        rng=state.session.rng.getstate();progress=copy.deepcopy(self.app.progress.to_dict())
        physics=copy.deepcopy({key:value for key,value in vars(state.session.reel).items() if key!='rng'})
        with patch('pygame.image.load',side_effect=AssertionError('Loaded during render')), \
             patch('pygame.transform.rotate',side_effect=AssertionError('Rotated during render')), \
             patch('pygame.transform.flip',side_effect=AssertionError('Flipped during render')):
            for _ in range(5):self.app.render()
        self.assertEqual(rng,state.session.rng.getstate());self.assertEqual(progress,self.app.progress.to_dict())
        self.assertEqual(physics,{key:value for key,value in vars(state.session.reel).items() if key!='rng'})

    def test_fishing_rod_is_not_repainted_on_top_of_foreground(self):
        state=self.fishing();self.app.states.update(.02)
        image,position,tip=self.shore.player.fishing_attachment(self.shore.camera)
        cover=image.get_bounding_rect().move(position)
        cover.top=cover.centery;cover.height=max(1,cover.height//2)
        original=self.app.world._draw_props
        def props(surface,layer,*args):
            original(surface,layer,*args)
            if layer=='occluder':surface.fill((255,0,255),cover)
        with patch.object(self.app.world,'_draw_props',side_effect=props):
            canvas=pygame.Surface((480,270));self.shore.draw(canvas)
            before=pygame.image.tobytes(canvas.subsurface(cover),'RGB')
            state.draw(canvas)
            self.assertEqual(before,pygame.image.tobytes(canvas.subsurface(cover),'RGB'))

    def test_walking_keeps_feet_fixed_and_does_not_animate_blocked_steps(self):
        player=self.shore.player
        player.x=100
        player.update(.1,1,(0,100.5))
        self.assertAlmostEqual(player.walk_time,.5/player.SPEED)
        self.assertEqual(player.screen_rect().bottom,player.feet_y)
        player.update(.1,1,(0,100.5));self.assertEqual(player.walk_time,0)
        self.assertEqual(player.direction,0)

    def test_boss_clips_restart_on_state_changes_and_freeze_during_pause(self):
        self.app.progress=prepared_progress(self.app.data)
        self.app.states.reset(HarborState(self.app));battle=BossState(self.app,self.app.states.current,'ancient_catfish')
        self.app.states.push(battle)
        battle.clip_time=1.3;battle.encounter.elapsed=battle.encounter.duration
        self.app.states.update(.01)
        self.assertEqual(battle.encounter.state,'reel');self.assertEqual(battle.clip_time,0)
        self.app.states.update(.04);self.assertAlmostEqual(battle.clip_time,.04)
        self.press(pygame.K_ESCAPE);self.app.states.update(5)
        self.assertAlmostEqual(battle.clip_time,.04)

    def test_scenery_animation_phase_follows_world_clock_across_state_changes(self):
        first=pygame.Surface((480,270));second=pygame.Surface((480,270))
        self.app.world.draw(first,0,self.shore.camera,clock=self.shore.time)
        self.app.world.draw(second,17.92,self.shore.camera,clock=self.shore.time)
        self.assertEqual(pygame.image.tobytes(first,'RGB'),pygame.image.tobytes(second,'RGB'))


if __name__=='__main__':unittest.main()
