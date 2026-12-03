"""Actual cast odds, discovery-only popups and repeat-catch return to shore."""
from collections import defaultdict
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

from fih.fishing.rules import bite_distribution, boss_bite_chance, secret_bite_chance
from fih.app import GameApp
from fih.core.config import Config
from fih.fishing.session import FishingSession
from fih.core.save import Progress
from fih.screens.fishing import FishingState
from fih.screens.harbor import HarborState
from tests.helpers.fishing_pilot import shake_input, shake_session_input
from tests.helpers.legendary_fixture import prepared_progress


class CatchResultsTests(unittest.TestCase):
    def setUp(self):
        self.directory = tempfile.TemporaryDirectory()
        self.app = GameApp(Config(window_size=(480, 270), audio_enabled=False,
            save_path=Path(self.directory.name) / 'progress.json'))
        self.app.progress = Progress(player_x=645)
        self.app.states.reset(HarborState(self.app))
        self.shore = self.app.states.current

    def tearDown(self):
        self.app.close()
        self.directory.cleanup()

    def press(self, key):
        self.app.handle_events([pygame.event.Event(pygame.KEYDOWN, key=key),
                               pygame.event.Event(pygame.KEYUP, key=key)])

    def catch(self):
        self.press(pygame.K_f)
        fishing = self.app.states.current
        fishing.session.rng.seed(2)
        for _ in range(2000):
            shake_input(self.app)
            self.app.states.update(1 / 60)
            if fishing.session.state == 'bite': break
        self.press(pygame.K_SPACE)
        for _ in range(10000):
            reel = fishing.session.reel
            held = reel.bar_y + reel.velocity * .2 > reel.fish_y
            with patch('pygame.key.get_pressed', return_value=defaultdict(bool, {pygame.K_SPACE: held})):
                self.app.states.update(1 / 120)
            if fishing.session.state in ('caught', 'escaped'): break
        self.assertEqual(fishing.session.state, 'caught')
        return fishing

    def test_saved_balaring_setup_needs_the_rightmost_legendary_pier(self):
        p = self.app.progress = prepared_progress(self.app.data)
        p.player_x, p.equipped_bait, p.bait_quantities = 641.5, 'worm', {'worm': 42}
        self.app.states.reset(HarborState(self.app))
        shore = self.app.states.current
        shore.notice_time = 0
        rules = FishingSession(self.app.data, p, 'harbor_pier', 'day').rules
        self.assertFalse(rules.boss_ready('ancient_catfish', 'harbor_pier', 'day'))
        self.assertTrue(rules.boss_ready('ancient_catfish', 'legendary_pier', 'day'))
        with patch.object(self.app.ui, 'outlined_label', wraps=self.app.ui.outlined_label) as labels:
            self.app.render()
        self.assertIn('Boss waters: farther right', [call.args[1] for call in labels.call_args_list])
        self.assertEqual(p.player_x, 641.5)

    def test_probability_is_from_the_actual_roll_including_the_boss_branch_and_spent_bait(self):
        for spot, seed, legendary in (('harbor_pier', 2, False), ('legendary_pier', 2, False), ('legendary_pier', 31, True)):
            with self.subTest(spot=spot, seed=seed):
                p = prepared_progress(self.app.data)
                p.equipped_bait, p.bait_quantities = 'worm', {'worm': 1}
                session = FishingSession(self.app.data, p, spot, 'day', random.Random(seed))
                boss_probability = boss_bite_chance(session.boss, session.rod, session.bait,
                    time='day', season=session.clock.season, weather=session.clock.weather) if spot == 'legendary_pier' else 0
                distribution = dict((fish['id'], probability) for fish, probability in bite_distribution(
                    session.pool, session.rod, session.bait, p.current_region, session.pool_spot, 'day',
                    p.discoveries, p.duplicate_streak, season=session.clock.season, weather=session.clock.weather))
                for _ in range(2000):
                    shake_session_input(session)
                    session.tick(1 / 60, False, 'day')
                    if session.state == 'bite': break
                self.assertEqual(session.state, 'bite')
                self.assertEqual(session.species['kind'] in ('regional_boss','final_boss'), legendary)
                secret_probability=secret_bite_chance(session.secret,session.rod,session.bait,
                    time='day',season=session.clock.season,weather=session.clock.weather) if session.secret else 0
                expected = boss_probability if legendary else (
                    session.species['fixed_bite_chance'] if session.species['kind'] in ('secret','trash') else
                    (1-boss_probability-session.optional_probability)*distribution[session.species['id']])
                self.assertAlmostEqual(session.catch_probability, expected)
                self.assertIsNone(p.equipped_bait)
                self.assertEqual(p.bait_quantities['worm'], 0)
                probability = session.catch_probability
                p.day, p.time_minutes, p.duplicate_streak = 16, 1260, 10
                self.assertEqual(session.catch_probability, probability)

    def test_first_discovery_is_compact_and_repeat_catches_return_without_a_popup(self):
        first = self.catch()
        self.assertTrue(first.session.new_discovery)
        self.app.states.update(1.1)
        with patch.object(self.app.ui, 'label', wraps=self.app.ui.label) as labels:
            self.app.render()
        shown = [call.args[1] for call in labels.call_args_list]
        self.assertIn('New fish!', shown)
        self.assertIn('New to bestiary!', shown)
        self.assertLess(first.DISCOVERY_RECT.width * first.DISCOVERY_RECT.height, 320 * 194 / 3)
        self.assertLess(self.shore.CATCH_SUMMARY_RECT.bottom, first.DISCOVERY_RECT.top)
        self.assertTrue(first.DISCOVERY_RECT.contains(first.discovery_menu.rects[0]))
        self.press(pygame.K_RETURN)
        self.assertIs(self.app.states.current, self.shore)
        repeated = self.catch()
        self.assertEqual(repeated.session.species['id'], first.session.species['id'])
        self.assertFalse(repeated.session.new_discovery)
        self.app.states.update(1.1)
        self.assertIs(self.app.states.current, self.shore)
        self.assertEqual(len(self.app.states.stack), 1)
        self.assertEqual(len(self.app.saves.load().inventory_fish), 2)
        with patch.object(self.app.ui, 'label', wraps=self.app.ui.label) as labels:
            self.app.render()
        shown = [call.args[1] for call in labels.call_args_list]
        self.assertNotIn('New fish!', shown)
        self.assertNotIn('Fish caught!', shown)
        for line in self.shore.catch_summary: self.assertIn(line, shown)
        self.press(pygame.K_f)
        self.assertIsInstance(self.app.states.current, FishingState)
        self.assertEqual(self.shore.catch_summary, ())
        self.assertIsNone(self.shore.catch_summary_image)

    def test_summary_for_every_species_fits_below_menu_and_has_no_background(self):
        rect = self.shore.CATCH_SUMMARY_RECT
        self.assertGreater(rect.top, self.shore.MENU_RECT.bottom)
        for fish in self.app.data.fish.values():
            self.shore.record_catch(fish, {'weight_kg': fish['weight_max_kg']}, .123456)
            surface = pygame.Surface((480, 270), pygame.SRCALPHA)
            with patch.object(self.app.ui, 'outlined_label', wraps=self.app.ui.outlined_label) as labels:
                self.shore.draw_catch_summary(surface)
            self.assertTrue(rect.contains(surface.get_bounding_rect()), fish['name'])
            self.assertEqual(surface.get_at(rect.topleft).a, 0)
            calls = labels.call_args_list
            self.assertEqual([call.args[1] for call in calls],
                [fish['name'], f"{fish['weight_max_kg']:.2f} kg", fish['rarity'].title(), '12.35%'])
            self.assertEqual({call.args[2][1] for call in calls}, {rect.centery})
            self.assertLess(calls[0].args[2][0], calls[1].args[2][0])
            self.assertLess(calls[1].args[2][0], calls[2].args[2][0])
            self.assertLess(calls[2].args[2][0], calls[3].args[2][0])
            name_width = self.app.ui.prompt.size(fish['name'])[0]
            image = self.shore.catch_summary_image
            image_rect = image.get_rect(midleft=(calls[0].args[2][0] - name_width // 2 + name_width + 6, rect.centery))
            self.assertLess(image_rect.right, calls[1].args[2][0])
            for x in range(image.get_width()):
                for y in range(image.get_height()):
                    pixel = image.get_at((x, y))
                    if pixel.a == 255:
                        self.assertEqual(surface.get_at((image_rect.x + x, image_rect.y + y)), pixel)

    def test_pity_probability_uses_the_pre_discovery_pool(self):
        p = prepared_progress(self.app.data)
        p.discoveries.pop('sardine')
        p.duplicate_streak = 10
        session = FishingSession(self.app.data, p, 'harbor_pier', 'day', random.Random(2))
        for _ in range(2000):
            shake_session_input(session)
            session.tick(1 / 60, False, 'day')
            if session.state == 'bite': break
        self.assertEqual(session.species['id'], 'sardine')
        secret_probability=secret_bite_chance(session.secret,session.rod,session.bait,
            time='day',season=session.clock.season,weather=session.clock.weather)
        self.assertAlmostEqual(session.catch_probability,1-session.optional_probability)


if __name__ == '__main__':
    unittest.main()
