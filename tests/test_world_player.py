"""Phase 2 regression checks for actual actors, map layers and dialogue input."""
from collections import defaultdict
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

os.environ["SDL_VIDEODRIVER"] = "dummy"
os.environ["SDL_AUDIODRIVER"] = "dummy"
os.environ["PYGAME_HIDE_SUPPORT_PROMPT"] = "1"

import pygame

from fih.app import GameApp
from fih.core.config import Config
from fih.world.player import Player
from fih.core.save import Progress
from fih.screens.dialogue import DialogueState
from fih.screens.harbor import HarborState
from fih.screens.overlays import MessageState, PauseState
from fih.screens.sea_chart import SeaChartState
from fih.ui.widgets import ScrollText


class WorldPlayerTests(unittest.TestCase):
    def setUp(self):
        self.directory = tempfile.TemporaryDirectory()
        self.app = GameApp(Config(window_size=(480, 270), audio_enabled=False,
                                  save_path=Path(self.directory.name) / "progress.json"))
        self.app.progress = Progress()
        self.app.states.replace(HarborState(self.app))
        pygame.event.clear()

    def tearDown(self):
        self.app.close()
        self.directory.cleanup()

    def press(self, key):
        self.app.handle_events([pygame.event.Event(pygame.KEYDOWN, key=key)])

    def advance(self, key, dt=0.1):
        keys = defaultdict(bool, {key: True})
        with patch("pygame.key.get_pressed", return_value=keys):
            self.app.states.update(dt)

    def test_both_characters_animate_mirror_and_preserve_feet(self):
        for character in ("boy", "girl"):
            with self.subTest(character=character):
                player = Player(self.app.assets, character, 300, 176)
                for direction in (1, -1):
                    for frame in range(4):
                        player.update(0.125, direction, (12, 754))
                        self.assertEqual(player.frame_index, (frame + 1) % 4)
                        self.assertEqual(player.screen_rect(100).midbottom,
                                         (round(player.x) - 100, 176))
                    source = player.frames[("walk", 1)][player.frame_index]
                    expected = pygame.transform.flip(source, True, False) if direction < 0 else source
                    self.assertEqual(pygame.image.tobytes(player.sprite, "RGBA"),
                                     pygame.image.tobytes(expected, "RGBA"))
                player.stop()
                for elapsed, index in ((1.86, 0), (1.90, 1), (2.01, 0)):
                    player.elapsed = elapsed
                    self.assertEqual(player.frame_index, index)
                    self.assertEqual(player.pose, "idle")

    def test_identical_movement_across_characters_frame_rates_and_controls(self):
        for character in ("boy", "girl"):
            for fps in (30, 60, 120):
                player = Player(self.app.assets, character, 100, 176)
                for _ in range(fps):
                    player.update(1 / fps, 1, (12, 754))
                self.assertAlmostEqual(player.x, 185)
        for key, facing in ((pygame.K_a, -1), (pygame.K_LEFT, -1),
                            (pygame.K_d, 1), (pygame.K_RIGHT, 1)):
            self.app.states.current.player.x = 300
            self.advance(key)
            self.assertAlmostEqual(self.app.progress.player_x, 300 + facing * 8.5)
            self.assertEqual(self.app.states.current.player.facing, facing)
        keys = defaultdict(bool, {pygame.K_a: True, pygame.K_d: True})
        before = self.app.progress.player_x
        with patch("pygame.key.get_pressed", return_value=keys):
            self.app.states.update(0.1)
        self.assertEqual(self.app.progress.player_x, before)
        self.assertEqual(self.app.states.current.player.pose, "idle")

    def test_focus_pause_chart_dialogue_and_errors_freeze_world_and_stop_walk_pose(self):
        for opener, expected in ((lambda: self.press(pygame.K_ESCAPE), PauseState),
                                 (lambda: self.press(pygame.K_m), SeaChartState),
                                 (lambda: self.press(pygame.K_e), DialogueState),
                                 (lambda: self.app.handle_events([
                                     pygame.event.Event(pygame.WINDOWFOCUSLOST)]), PauseState),
                                 (lambda: self.app.states.push(MessageState(
                                     self.app, "Notice", "A message")), MessageState)):
            with self.subTest(overlay=expected.__name__):
                harbor = self.app.states.current
                harbor.player.x = 48
                self.advance(pygame.K_d)
                before = (harbor.player.x, harbor.player.elapsed, harbor.elapsed)
                self.assertEqual(harbor.player.pose, "walk")
                opener()
                self.assertIsInstance(self.app.states.current, expected)
                self.assertEqual(harbor.player.pose, "idle")
                self.assertEqual(harbor.player.walk_time, 0)
                self.advance(pygame.K_d, 1)
                self.assertEqual((harbor.player.x, harbor.player.elapsed, harbor.elapsed), before)
                self.press(pygame.K_ESCAPE)
                self.assertIs(self.app.states.current, harbor)

    def test_all_npc_portraits_dialogue_and_interaction_range(self):
        harbor = self.app.states.current
        for npc in self.app.world.map["npcs"]:
            harbor.player.x = npc["x"]
            self.press(pygame.K_e)
            dialogue = self.app.states.current
            self.assertIsInstance(dialogue, DialogueState)
            self.assertIs(dialogue.portrait, self.app.assets.image(
                f"assets/npcs/{npc['id']}/portrait.png"))
            self.assertLessEqual(dialogue.content.rect.bottom, 178)
            self.assertGreaterEqual(dialogue.menu.rects[0].top, 194)
            self.app.render()
            self.press(pygame.K_ESCAPE)
        harbor.player.x = 470
        self.press(pygame.K_e)
        self.assertIs(self.app.states.current, harbor)
        self.assertIn("closer", harbor.notice)
        self.assertIsNotNone(self.app.world.nearest_npc(48 + 28))
        self.assertIsNone(self.app.world.nearest_npc(48 + 29))

    def test_scrollable_dialogue_reaches_end_without_clipping_or_world_input(self):
        message = " ".join(f"Word{i}" for i in range(120)) + " LAST_WORD"
        dialogue = DialogueState(self.app, "harbor_guide", "Harbor guide", message)
        self.app.states.push(dialogue)
        self.assertGreater(dialogue.content.max_offset, 0)
        self.press(pygame.K_END)
        self.assertEqual(dialogue.content.offset, dialogue.content.max_offset)
        self.assertIn("LAST_WORD", dialogue.content.lines[-1])
        self.press(pygame.K_HOME)
        self.assertEqual(dialogue.content.offset, 0)
        self.press(pygame.K_PAGEDOWN)
        self.assertEqual(dialogue.content.offset, dialogue.content.visible_rows)
        self.app.handle_events([pygame.event.Event(pygame.MOUSEWHEEL, y=-100)])
        self.assertEqual(dialogue.content.offset, dialogue.content.max_offset)
        old_offset = dialogue.content.offset
        self.press(pygame.K_f)
        self.assertEqual(dialogue.content.offset, old_offset)
        surface = pygame.Surface((480, 270), pygame.SRCALPHA)
        dialogue.content.draw(surface)
        allowed = dialogue.content.rect.union(dialogue.content.scrollbar_rect)
        self.assertTrue(allowed.contains(surface.get_bounding_rect()))

    def test_wrapping_keeps_long_words_and_restores_surface_clip(self):
        content = "x" * 180 + "\nEnd"
        box = ScrollText(content, (20, 20, 100, 48), self.app.ui.body)
        self.assertEqual("".join(box.lines), "x" * 180 + "End")
        self.assertTrue(all(self.app.ui.body.size(line)[0] <= 100 for line in box.lines))
        surface = pygame.Surface((200, 100), pygame.SRCALPHA)
        clip = pygame.Rect(25, 25, 40, 30)
        surface.set_clip(clip)
        box.draw(surface)
        self.assertEqual(surface.get_clip(), clip)
        self.assertTrue(clip.contains(surface.get_bounding_rect()))

    def test_stall_counter_hides_merchant_body_but_not_player_on_walkway(self):
        calls = []

        class TraceSurface(pygame.Surface):
            def __init__(self): super().__init__((480,270))
            def blit(self, image, position, **kwargs):
                calls.append((image, position))
                return super().blit(image,position,**kwargs)

        class TracePlayer:
            def draw(self, surface, camera): calls.append(("PLAYER", (0, 0)))

        self.app.world.draw(TraceSurface(), 0, 0, TracePlayer())
        actor = next(i for i, call in enumerate(calls) if call[0] == "PLAYER")
        counter = self.app.assets.image(
            "assets/environments/balaring_harbor/enhanced/buildings/fish_stall_counter.png")
        counter_index = next(i for i, (image, position) in enumerate(calls) if image is counter)
        self.assertLess(counter_index, actor)
        for npc, frames in self.app.world.npcs:
            self.assertTrue(any(image is frames[0] for image, position in calls[:counter_index]))

    def test_stall_walkway_visibility_respects_explicit_near_props(self):
        for region in list(self.app.data.levels)[:-1]:
            world = self.app.get_world(region)
            merchant = next(npc for npc in world.map['npcs'] if npc['id'] == 'fish_merchant')
            for character in ('boy', 'girl'):
                for offset in (-28, -14, 0, 14, 28):
                    for direction in (-1, 0, 1):
                        with self.subTest(region=region, character=character, offset=offset, direction=direction):
                            player = Player(self.app.assets, character, merchant['x'] + offset, world.map['ground_y'])
                            player.update(.125, direction, world.map['walk_bounds'])
                            camera = world.camera_for(player.x)
                            surface = pygame.Surface((480, 270))
                            world.draw(surface, 0, camera, player)
                            occlusion = pygame.Surface((480,270),pygame.SRCALPHA)
                            world._draw_props(occlusion,'occluder',camera)
                            rect = player.screen_rect(camera)
                            sprite = player.sprite
                            for x in range(sprite.get_width()):
                                for y in range(sprite.get_height()):
                                    pixel = sprite.get_at((x, y))
                                    if pixel.a == 255:
                                        foreground=occlusion.get_at((rect.x+x,rect.y+y))
                                        expected=foreground[:3] if foreground.a==255 else pixel[:3]
                                        self.assertEqual(surface.get_at((rect.x + x, rect.y + y))[:3], expected)

    def test_loaded_position_clamps_and_animation_uses_only_cached_frames(self):
        self.app.progress.player_x = 9999
        self.app.states.replace(HarborState(self.app))
        self.assertEqual(self.app.progress.player_x, 754)
        self.assertEqual(self.app.states.current.camera, 480)
        self.app.render()  # Warm the UI's first-use image cache too.
        with patch("pygame.image.load", side_effect=AssertionError("Per-frame asset load")), \
             patch("pygame.transform.flip", side_effect=AssertionError("Per-frame mirroring")):
            for direction in (-1, 1):
                for _ in range(30):
                    self.advance(pygame.K_a if direction < 0 else pygame.K_d)
                    self.app.render()


if __name__ == "__main__":
    unittest.main()
