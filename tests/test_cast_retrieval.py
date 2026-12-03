"""Voluntary cast retrieval, hold/stow toggles and the compact region card."""
import copy
import os
from pathlib import Path
import random
import tempfile
import unittest
from unittest.mock import patch

os.environ['SDL_VIDEODRIVER'] = 'dummy'
os.environ['SDL_AUDIODRIVER'] = 'dummy'
os.environ['PYGAME_HIDE_SUPPORT_PROMPT'] = '1'
import pygame

from fih.app import GameApp
from fih.core.config import Config
from fih.fishing.session import FishingSession
from fih.core.save import Progress
from fih.screens.harbor import HarborState
from fih.screens.fishing import FishingState
from tests.helpers.fishing_pilot import shake_input, shake_session_input


class CastRetrievalTests(unittest.TestCase):
    def setUp(self):
        self.directory = tempfile.TemporaryDirectory()
        self.app = GameApp(Config(window_size=(480, 270), audio_enabled=False,
            save_path=Path(self.directory.name) / 'progress.json'))
        self.app.progress = Progress(player_x=645, bait_quantities={'worm': 2}, equipped_bait='worm')
        self.app.states.reset(HarborState(self.app))
        self.shore = self.app.states.current

    def tearDown(self):
        self.app.close()
        self.directory.cleanup()

    def press(self, key, **kwargs):
        self.app.handle_events([pygame.event.Event(pygame.KEYDOWN, key=key, **kwargs), pygame.event.Event(pygame.KEYUP, key=key)])

    def test_empty_cast_can_be_retrieved_before_or_during_shake_without_spending_or_rolling(self):
        for shaking in (False, True):
            p = Progress(equipped_bait='worm', bait_quantities={'worm': 2})
            session = FishingSession(self.app.data, p, 'harbor_pier', 'day', random.Random(4))
            if shaking: session.tick(.4, False, 'day')
            before, rng = copy.deepcopy(p.to_dict()), session.rng.getstate()
            self.assertTrue(session.retrieve())
            self.assertFalse(session.retrieve())
            self.assertFalse(session.hook())
            self.assertIsNone(session.tick(.2, True, 'day'))
            self.assertEqual(session.tick(.2, True, 'day'), 'cancelled')
            self.assertIsNone(session.tick(100, True, 'day'))
            self.assertEqual(p.to_dict(), before)
            self.assertEqual(session.rng.getstate(), rng)

    def test_f_pulls_back_with_existing_animation_then_returns_to_same_held_rod(self):
        self.press(pygame.K_f)
        fishing = self.app.states.current
        self.app.states.update(.4)
        self.assertEqual(fishing.session.state, 'shaking')
        before_bait = dict(self.app.progress.bait_quantities)
        self.press(pygame.K_f, repeat=True)
        self.assertEqual(fishing.session.state, 'shaking')
        self.press(pygame.K_f)
        self.assertEqual(fishing.session.state, 'retrieving')
        self.assertEqual(self.shore.player.action, 'catch_failed')
        self.app.states.update(.2)
        self.app.render()
        self.app.states.update(.2)
        self.assertIs(self.app.states.current, self.shore)
        self.assertTrue(self.shore.using_rod)
        self.assertEqual(self.shore.player.held_rod_id, 'wooden_rod')
        self.assertEqual(self.app.progress.bait_quantities, before_bait)
        self.assertEqual(self.app.progress.inventory_fish, [])
        self.press(pygame.K_f)
        self.assertIsInstance(self.app.states.current, FishingState)

    def test_bite_and_reeling_cannot_be_retrieved_or_change_progress(self):
        for reeling in (False, True):
            p = Progress(equipped_bait='worm', bait_quantities={'worm': 1})
            session = FishingSession(self.app.data, p, 'harbor_pier', 'day', random.Random(2))
            for _ in range(2000):
                shake_session_input(session)
                session.tick(1 / 60, False, 'day')
                if session.state == 'bite': break
            self.assertEqual(session.state, 'bite')
            if reeling: self.assertTrue(session.hook())
            state, timer, reel = session.state, session.timer, session.reel
            before, rng = copy.deepcopy(p.to_dict()), session.rng.getstate()
            self.assertFalse(session.retrieve())
            self.assertEqual((session.state, session.timer, session.reel), (state, timer, reel))
            self.assertEqual(p.to_dict(), before)
            self.assertEqual(session.rng.getstate(), rng)
            self.assertEqual(p.bait_quantities['worm'], 0)
            self.assertEqual(p.discoveries, {})
            self.assertEqual(p.inventory_fish, [])

    def test_f_during_bite_ready_and_active_reel_preserves_encounter_and_controls(self):
        self.press(pygame.K_f)
        fishing = self.app.states.current
        fishing.session.rng.seed(2)
        for _ in range(2000):
            shake_input(self.app)
            self.app.states.update(1 / 60)
            if fishing.session.state == 'bite': break
        self.assertEqual(fishing.session.state, 'bite')

        def ignored_f():
            before = copy.deepcopy(self.app.progress.to_dict())
            saved = self.app.config.save_path.read_bytes()
            state = (fishing.session.state, fishing.session.timer, self.shore.player.action)
            with patch.object(self.app.audio, 'play_sfx') as sound:
                for repeat in (False, True, False):
                    self.press(pygame.K_f, repeat=repeat)
                sound.assert_not_called()
            self.assertIs(self.app.states.current, fishing)
            self.assertEqual((fishing.session.state, fishing.session.timer, self.shore.player.action), state)
            self.assertEqual(self.app.progress.to_dict(), before)
            self.assertEqual(self.app.config.save_path.read_bytes(), saved)
            self.app.render()

        ignored_f()
        self.press(pygame.K_SPACE)
        self.assertEqual(fishing.session.state, 'reeling')
        reel = fishing.session.reel
        self.assertEqual(reel.ready_remaining, 1)
        ignored_f()
        self.assertEqual(reel.ready_remaining, 1)
        for _ in range(61): self.app.states.update(1 / 60)
        self.assertEqual(reel.ready_remaining, 0)
        self.assertGreater(reel.elapsed, 0)
        before = (reel.progress, reel.bar_y, reel.fish_y, reel.elapsed)
        ignored_f()
        self.assertIs(fishing.session.reel, reel)
        self.assertEqual((reel.progress, reel.bar_y, reel.fish_y, reel.elapsed), before)
        self.app.states.update(1 / 60)
        self.assertGreater(reel.elapsed, before[-1])

    def test_one_toggles_hold_stow_and_utilities_preserve_the_active_tool(self):
        self.press(pygame.K_1, repeat=True)
        self.assertTrue(self.shore.using_rod)
        for held in (False, True):
            self.press(pygame.K_1)
            self.assertEqual(self.shore.using_rod, held)
            for key in (pygame.K_2, pygame.K_3, pygame.K_BACKQUOTE):
                self.press(key)
                self.press(key)
                self.assertIs(self.app.states.current, self.shore)
                self.assertEqual(self.shore.using_rod, held)
        self.press(pygame.K_f, repeat=True)
        self.assertIs(self.app.states.current, self.shore)

    def test_region_title_and_summary_fit_the_smaller_card(self):
        card = self.shore.REGION_HUD_RECT
        self.assertLess(card.width * card.height, 156 * 40 * .75)
        for level in self.app.data.levels.values():
            self.assertLessEqual(self.app.ui.small.size(level['name'])[0], 118)
        with patch.object(self.app.ui, 'label', wraps=self.app.ui.label) as labels:
            self.shore.draw_status_hud(self.app.canvas)
        for call in labels.call_args_list:
            label = call.args[1]
            if label == self.app.world.map['name'] or label.startswith(('Level ', 'Index ')):
                font = call.args[3] if len(call.args) > 3 else self.app.ui.body
                self.assertTrue(card.contains(pygame.Rect(call.args[2], font.size(label))))


if __name__ == '__main__':
    unittest.main()
