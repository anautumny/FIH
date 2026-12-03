import copy
import json
import math
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

os.environ["SDL_VIDEODRIVER"] = "dummy"
os.environ["SDL_AUDIODRIVER"] = "dummy"
os.environ["PYGAME_HIDE_SUPPORT_PROMPT"] = "1"

import pygame

from fih.audio.manager import AudioManager
from fih.app import GameApp
from fih.core.assets import AssetError, AssetManager
from fih.core.config import Config, ROOT, viewport
from fih.core.data import GameData
from fih.core.save import Progress, SaveManager
from fih.screens.character import CharacterSelectState
from fih.screens.harbor import HarborState
from fih.screens.main_menu import MainMenuState
from fih.screens.overlays import ConfirmState, MessageState, PauseState
from fih.screens.sea_chart import SeaChartState
from fih.core.state import State, StateManager
from tools.audit_project import audit


class SaveTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = GameData(AssetManager())

    def setUp(self):
        self.directory = tempfile.TemporaryDirectory()
        self.path = Path(self.directory.name) / "progress.json"
        self.manager = SaveManager(self.path, self.data)

    def tearDown(self):
        self.directory.cleanup()

    def test_roundtrip_all_fields_and_permanent_discoveries(self):
        p = Progress(character="girl", gold=250, owned_rods=["wooden_rod", "copper_rod"],
                     equipped_rod="copper_rod", bait_quantities={"worm": 3}, equipped_bait="worm",
                     inventory_fish=[{"fish_id": "sardine", "weight_kg": 0.3}],
                     completed_regions=["level_01"], unlocked_regions=["level_01", "level_02"],
                     current_region="level_02", captured_bosses=["ancient_catfish"],
                     discoveries={f["id"]: 2 for f in self.data.regional_fish("level_01")},
                     day=3, time_minutes=1170, duplicate_streak=5, player_x=300.25)
        self.assertTrue(self.manager.save(p))
        self.assertEqual(self.manager.load(), p)
        p.inventory_fish.clear()
        self.assertTrue(self.manager.save(p))
        self.assertEqual(self.manager.load().discoveries["sardine"], 2)

    def test_missing_corrupted_and_invalid_json_shapes(self):
        self.assertIsNone(self.manager.load())
        self.assertEqual(self.manager.error, "")
        for content in ("{broken", "[]", "null", '{"version": true}', '{"version": 99}', '{"version": 1}'):
            with self.subTest(content=content):
                self.path.write_text(content)
                self.assertIsNone(self.manager.load())
                self.assertTrue(self.manager.error)
                self.assertEqual(self.path.read_text(), content)
        self.assertTrue(self.manager.save(Progress()))
        backup = list(self.path.parent.glob("progress.broken-*.json"))
        self.assertEqual(len(backup), 1)
        self.assertEqual(backup[0].read_text(), '{"version": 1}')

    def test_invalid_fields_and_forged_unlocks_rejected(self):
        invalid = [("gold", -1), ("day", True), ("time_minutes", math.nan),
                   ("time_minutes", 1440), ("player_x", math.inf),
                   ("owned_rods", ["missing_rod"]), ("owned_rods", [[]]),
                   ("equipped_rod", "abyssal_rod"), ("equipped_bait", "worm"),
                   ("bait_quantities", {"worm": -1}), ("discoveries", {"sardine": 0}),
                   ("captured_bosses", ["ancient_catfish"]),
                   ("completed_regions", ["level_01"]),
                   ("unlocked_regions", ["level_01", "level_02"]),
                   ("current_region", "level_05"),
                   ("inventory_fish", [{"fish_id": "sardine", "weight_kg": 20}])]
        for field, value in invalid:
            with self.subTest(field=field, value=value):
                p = Progress()
                setattr(p, field, value)
                self.assertFalse(self.manager.save(p))
                self.assertFalse(self.path.exists())

    def test_atomic_write_failure_preserves_previous_save(self):
        self.assertTrue(self.manager.save(Progress(gold=50)))
        original = self.path.read_bytes()
        with patch('fih.core.save.os.replace', side_effect=OSError("simulated disk failure")):
            self.assertFalse(self.manager.save(Progress(gold=100)))
        self.assertEqual(self.path.read_bytes(), original)
        self.assertEqual(list(self.path.parent.glob("*.tmp")), [])


class StateTests(unittest.TestCase):
    def test_overlay_blocks_updates_and_input_but_draws_underlying_state(self):
        history = []

        class Recorder(State):
            def enter(self): history.append("enter")
            def exit(self): history.append("exit")
            def resume(self): history.append("resume")
            def handle_event(self, event): history.append("event")
            def update(self, dt): history.append("update")
            def draw(self, surface): history.append("draw")

        class Overlay(Recorder):
            transparent = True

        states = StateManager()
        states.push(Recorder(None))
        states.push(Overlay(None))
        states.handle_event(None)
        states.update(0.1)
        states.draw(None)
        self.assertEqual(history, ["enter", "enter", "event", "update", "draw", "draw"])
        states.pop()
        self.assertEqual(history[-2:], ["exit", "resume"])
        states.reset(Recorder(None))
        self.assertEqual(len(states.stack), 1)
        self.assertEqual(history[-2:], ["exit", "enter"])

    def test_library_references_and_database_integrity(self):
        report = audit()
        self.assertEqual(report["errors"], [])
        self.assertEqual(report["counts"]["asset_pngs"], 1077)


class AppTests(unittest.TestCase):
    def setUp(self):
        self.directory = tempfile.TemporaryDirectory()
        self.save_path = Path(self.directory.name) / "save.json"
        self.app = GameApp(Config(window_size=(480, 270), save_path=self.save_path))
        pygame.event.clear()

    def tearDown(self):
        self.app.close()
        self.directory.cleanup()

    def press(self, key):
        self.app.handle_events([pygame.event.Event(pygame.KEYDOWN, key=key)])

    def start(self):
        self.press(pygame.K_RETURN)
        self.assertIsInstance(self.app.states.current, CharacterSelectState)
        self.press(pygame.K_RIGHT)
        self.press(pygame.K_RETURN)
        self.assertIsInstance(self.app.states.current, HarborState)

    def test_menu_character_pause_save_continue_flow(self):
        self.assertNotIn('Continue', [item.label for item in self.app.states.current.menu.items])
        self.start()
        self.assertEqual(self.app.progress.character, "girl")
        self.assertEqual(self.app.saves.load().owned_rods, ["wooden_rod"])
        self.app.states.current.player.update(1, 1, self.app.world.map["walk_bounds"])
        self.app.progress.player_x = self.app.states.current.player.x
        old_x = self.app.progress.player_x
        self.press(pygame.K_ESCAPE)
        self.assertIsInstance(self.app.states.current, PauseState)
        self.app.states.update(1)
        self.assertEqual(self.app.progress.player_x, old_x)
        self.app.states.current.to_menu()
        self.assertIsInstance(self.app.states.current, MainMenuState)
        self.assertEqual(self.app.states.current.menu.items[0].label, 'Continue')
        self.press(pygame.K_RETURN)
        self.assertAlmostEqual(self.app.states.current.player.x, old_x)
        self.assertEqual(self.app.progress.character, "girl")

    def test_new_game_confirmation_and_cancel_preserve_progress(self):
        self.start()
        self.app.progress.gold = 123
        self.assertTrue(self.app.save_progress())
        self.app.states.reset(MainMenuState(self.app))
        old_save = self.save_path.read_bytes()
        self.press(pygame.K_DOWN)
        self.press(pygame.K_RETURN)
        self.assertIsInstance(self.app.states.current, ConfirmState)
        self.press(pygame.K_ESCAPE)
        self.assertEqual(self.save_path.read_bytes(), old_save)
        self.assertIsInstance(self.app.states.current, MainMenuState)

    def test_chart_lock_and_fishing_do_not_bypass_progression(self):
        self.start()
        original = copy.deepcopy(self.app.progress)
        self.press(pygame.K_m)
        self.assertIsInstance(self.app.states.current, SeaChartState)
        self.press(pygame.K_RIGHT)
        self.press(pygame.K_RETURN)
        self.assertIsInstance(self.app.states.current, SeaChartState)
        self.assertIn("Locked", self.app.states.current.notice)
        self.assertEqual(self.app.progress, original)
        self.press(pygame.K_ESCAPE)
        self.press(pygame.K_f)
        self.assertIsInstance(self.app.states.current, HarborState)
        self.assertEqual(self.app.progress, original)

    def test_corrupt_save_disables_continue_and_failed_save_blocks_quit(self):
        self.save_path.write_text("{broken")
        self.app.states.reset(MainMenuState(self.app))
        self.assertNotIn('Continue', [item.label for item in self.app.states.current.menu.items])
        self.assertTrue(self.app.saves.error)
        self.assertEqual(self.save_path.read_text(), "{broken")
        self.start()
        self.assertTrue(list(self.save_path.parent.glob("save.broken-*.json")))
        previous = self.save_path.read_bytes()
        with patch.object(self.app.saves, "save", return_value=False):
            with self.assertLogs("fih.app", level="ERROR"):
                self.app.request_quit()
        self.assertTrue(self.app.running)
        self.assertIsInstance(self.app.states.current, MessageState)
        self.assertEqual(self.save_path.read_bytes(), previous)

    def test_world_bounds_camera_and_dt(self):
        self.start()
        player = self.app.states.current.player
        player.x = 76
        bounds = self.app.world.map["walk_bounds"]
        for _ in range(60):
            player.update(1 / 60, 1, bounds)
        self.assertAlmostEqual(player.x, 161)
        player.update(100, 1, bounds)
        self.assertEqual(player.x, bounds[1])
        self.assertEqual(self.app.world.camera_for(player.x), 480)
        player.update(100, -1, bounds)
        self.assertEqual(player.x, bounds[0])
        self.assertEqual(self.app.world.camera_for(player.x), 0)

    def test_assets_are_cwd_independent_and_rendering_does_not_reload(self):
        old_cwd = Path.cwd()
        try:
            os.chdir(self.directory.name)
            self.start()
            for _ in range(2):
                self.app.states.update(1 / 60)
                self.app.render()
            with patch("pygame.image.load", side_effect=AssertionError("Image loaded in frame")), \
                 patch("pygame.font.Font", side_effect=AssertionError("Font loaded in frame")), \
                 patch("pygame.mixer.music.load", side_effect=AssertionError("Music restarted in frame")):
                for _ in range(120):
                    self.app.states.update(1 / 60)
                    self.app.render()
            with self.assertRaises(AssetError):
                self.app.assets.resolve("../outside.png")
            with self.assertRaises(AssetError):
                self.app.assets.image("assets/missing.png")
            self.assertIs(self.app.assets.image("assets/ui/icons/coin.png", (10, 10)),
                          self.app.assets.image("assets/ui/icons/coin.png", (10, 10)))
        finally:
            os.chdir(old_cwd)

    def test_window_resize_mouse_mapping_and_input_transition(self):
        self.app.handle_events([pygame.event.Event(pygame.VIDEORESIZE, w=1000, h=600)])
        self.assertEqual(viewport(self.app.window.get_size()), (20, 30, 960, 540))
        self.assertIsNone(self.app.logical_mouse((1, 1)))
        # New Adventure text action, in scaled/letterboxed screen coordinates.
        new_rect = next(rect for rect, item in zip(self.app.states.current.menu.rects,
                        self.app.states.current.menu.items) if item.label == 'New Adventure')
        self.app.handle_events([pygame.event.Event(pygame.MOUSEBUTTONDOWN, button=1,
                                                   pos=(20 + new_rect.centerx * 2, 30 + new_rect.centery * 2))])
        self.assertIsInstance(self.app.states.current, CharacterSelectState)
        self.app.handle_events([pygame.event.Event(pygame.KEYDOWN, key=pygame.K_RETURN),
                                pygame.event.Event(pygame.KEYDOWN, key=pygame.K_ESCAPE)])
        self.assertIsInstance(self.app.states.current, HarborState)
        self.app.handle_events([pygame.event.Event(pygame.WINDOWFOCUSLOST)])
        self.assertIsInstance(self.app.states.current, PauseState)

    def test_audio_silent_fallback_and_track_idempotence(self):
        pygame.mixer.quit()
        with patch("pygame.mixer.init", side_effect=pygame.error("No device")):
            with self.assertLogs('fih.audio.manager', level="WARNING"):
                audio = AudioManager(enabled=True)
        self.assertFalse(audio.enabled)
        audio.play_music("main_menu")
        audio.play_sfx("select")
        audio.play_ambience("ocean_waves")
        audio.set_volume(0.5)
        audio.stop()
        pygame.mixer.init()
        audio = AudioManager()
        with patch("pygame.mixer.music.load", wraps=pygame.mixer.music.load) as load:
            audio.play_music("main_menu")
            audio.play_music("main_menu")
            self.assertEqual(load.call_count, 1)
        self.assertIs(audio.sound("select"), audio.sound("select"))


if __name__ == "__main__":
    unittest.main()
