"""Screen fitting, mode switching, pointer mapping and saved preferences."""
import json
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

os.environ['SDL_VIDEODRIVER'] = 'dummy'
os.environ['SDL_AUDIODRIVER'] = 'dummy'
os.environ['PYGAME_HIDE_SUPPORT_PROMPT'] = '1'
import pygame
from fih.app import GameApp
from fih.core.config import Config, fit_window_size, viewport
from fih.screens.overlays import DisplayState, PauseState
from fih.core.settings import DisplaySettings


class DisplayTests(unittest.TestCase):
    def setUp(self):
        self.directory = tempfile.TemporaryDirectory()
        self.config = Config(audio_enabled=False, window_size=(480, 270),
                             save_path=Path(self.directory.name) / 'progress.json')
        self.app = GameApp(self.config)

    def tearDown(self):
        self.app.close()
        self.directory.cleanup()

    def press(self, key, **kwargs):
        self.app.handle_events([pygame.event.Event(pygame.KEYDOWN, key=key, **kwargs)])

    def test_small_screen_startup_leaves_space_for_window_and_taskbar(self):
        self.app.close()
        with patch('pygame.display.get_desktop_sizes', return_value=[(1024, 600)]):
            self.app = GameApp(Config(audio_enabled=False, save_path=self.config.save_path))
        width, height = self.app.window.get_size()
        self.assertLessEqual(width, 960)
        self.assertLessEqual(height, 504)
        self.assertFalse(self.app.fullscreen)
        self.app.render()

    def test_entire_canvas_fits_even_below_native_resolution(self):
        for size in ((320, 180), (620, 200), (400, 400), (1, 1), (1366, 768), (800, 600)):
            x, y, width, height = viewport(size)
            self.assertGreaterEqual(x, 0)
            self.assertGreaterEqual(y, 0)
            self.assertLessEqual(x + width, size[0])
            self.assertLessEqual(y + height, size[1])
            self.app.handle_events([pygame.event.Event(pygame.VIDEORESIZE, w=size[0], h=size[1])])
            self.assertEqual(self.app.window.get_size(), size)
            self.app.render()
            self.assertEqual(self.app.logical_mouse((x, y)), (0, 0))
            self.assertIsNotNone(self.app.logical_mouse((x + width - 1, y + height - 1)))
            if x:
                self.assertIsNone(self.app.logical_mouse((x - 1, y)))
        self.assertEqual(viewport((1000, 600)), (20, 30, 960, 540))
        self.assertEqual(fit_window_size((480, 270), (1920, 1080)), (480, 270))

    def test_shortcuts_preserve_screen_restore_window_and_save_choice(self):
        original = self.app.states.current
        self.app.render()  # A live subsurface must be released during the switch.
        self.press(pygame.K_F11)
        self.assertTrue(self.app.fullscreen)
        self.assertIs(self.app.states.current, original)
        self.app.render()
        self.app.handle_events([pygame.event.Event(pygame.VIDEORESIZE, w=300, h=200)])
        self.assertTrue(self.app.fullscreen)
        self.press(pygame.K_F11, repeat=True)
        self.assertTrue(self.app.fullscreen)
        self.press(pygame.K_RETURN, mod=pygame.KMOD_ALT)
        self.assertFalse(self.app.fullscreen)
        self.assertEqual(self.app.window.get_size(), (480, 270))
        self.app.render()
        self.press(pygame.K_F11)
        self.app.close()
        self.app = GameApp(self.config)
        self.assertTrue(self.app.fullscreen)
        self.app.render()

    def test_menu_mouse_works_in_small_letterboxed_window(self):
        menu = self.app.states.current.menu
        menu.selected = next(i for i, item in enumerate(menu.items) if item.label == 'Display')
        self.press(pygame.K_RETURN)
        self.assertIsInstance(self.app.states.current, DisplayState)
        self.app.handle_events([pygame.event.Event(pygame.VIDEORESIZE, w=400, h=250)])
        self.app.render()
        screen = self.app.states.current
        x, y, width, height = viewport(self.app.window.get_size())
        center = screen.menu.rects[0].center
        position = (x + round(center[0] * width / 480), y + round(center[1] * height / 270))
        self.app.handle_events([pygame.event.Event(pygame.MOUSEBUTTONDOWN, button=1, pos=position)])
        self.assertTrue(self.app.fullscreen)
        self.assertIs(self.app.states.current, screen)
        self.app.render()
        self.press(pygame.K_ESCAPE)
        self.app.states.push(PauseState(self.app))
        self.assertIn('Display', [item.label for item in self.app.states.current.menu.items])
        self.app.render()

    def test_failed_mode_change_keeps_previous_mode(self):
        original = pygame.display.set_mode
        calls = 0
        def fail_once(*args, **kwargs):
            nonlocal calls
            calls += 1
            if calls == 1:
                raise pygame.error('Unsupported')
            return original(*args, **kwargs)
        with patch('pygame.display.set_mode', side_effect=fail_once):
            self.app.toggle_fullscreen()
        self.assertFalse(self.app.fullscreen)
        self.assertTrue(self.app.display_settings.error)
        self.app.render()

    def test_invalid_preferences_fall_back_and_failed_save_preserves_file(self):
        path = Path(self.directory.name) / 'display-settings.json'
        for document in ('[]', '{', '{"fullscreen": 1}', '{"fullscreen": "false"}'):
            path.write_text(document)
            settings = DisplaySettings(path)
            self.assertFalse(settings.fullscreen)
            self.assertTrue(settings.error)
        settings = DisplaySettings(path)
        self.assertTrue(settings.save(True))
        with patch('fih.core.settings.os.replace', side_effect=OSError('Read only')):
            self.assertFalse(settings.save(False))
        self.assertEqual(json.loads(path.read_text()),
                         {'fullscreen': True, 'boss_animations': True, 'boss_notifications': True})
        self.assertEqual(list(path.parent.glob('display-*.tmp')), [])


if __name__ == '__main__':
    unittest.main()
