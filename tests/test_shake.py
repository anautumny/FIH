"""Shake requires real input, honors lure speed and preserves fishing rewards."""
import math
import os
from pathlib import Path
import random
import tempfile
import unittest

os.environ['SDL_VIDEODRIVER'] = 'dummy'
os.environ['SDL_AUDIODRIVER'] = 'dummy'
os.environ['PYGAME_HIDE_SUPPORT_PROMPT'] = '1'
import pygame

from fih.fishing.rules import shake_hits_required
from fih.app import GameApp
from fih.core.assets import AssetManager
from fih.core.config import Config
from fih.core.data import GameData
from fih.fishing.session import FishingSession
from fih.core.save import Progress
from fih.fishing.shake import ShakeSequence
from fih.screens.harbor import HarborState
from tests.helpers.fishing_pilot import shake_input, shake_session_input


class ShakeRulesTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = GameData(AssetManager())

    def test_lure_and_bait_shorten_sequence_across_all_rods(self):
        rods = sorted(self.data.rods.values(), key=lambda rod: rod['lure_speed_pct'])
        counts = [shake_hits_required(rod) for rod in rods]
        self.assertEqual(counts, sorted(counts, reverse=True))
        self.assertEqual(shake_hits_required(self.data.rods['wooden_rod']), 14.58)
        self.assertEqual(shake_hits_required(self.data.rods['copper_rod']), 11.52)
        self.assertEqual(shake_hits_required(self.data.rods['leviathan_rod']), 2)
        self.assertEqual(len(set(counts)), len(rods))
        for rod in rods:
            self.assertGreaterEqual(shake_hits_required(rod), 2)
            for bait in self.data.baits.values():
                self.assertLessEqual(shake_hits_required(rod, bait), shake_hits_required(rod))
        self.assertLess(shake_hits_required(self.data.rods['wooden_rod'], self.data.baits['worm']), 14.58)

    def test_higher_lure_shortens_actual_casts_for_the_same_timing_quality(self):
        rods = sorted(self.data.rods.values(), key=lambda rod: rod['lure_speed_pct'])
        for timing, offset in (('perfect', 0), ('good', -.15), ('early', -1)):
            durations = {}
            for rod in rods:
                p = Progress(owned_rods=list(dict.fromkeys(['wooden_rod', rod['id']])), equipped_rod=rod['id'])
                session = FishingSession(self.data, p, 'harbor_pier', 'day', random.Random(2))
                session.shake = ShakeSequence(session.shake.required, random.Random(42))
                frames = 0
                for _ in range(4000):
                    when = max(0, session.shake.TARGET_TIME + offset)
                    if session.state == 'shaking' and session.shake.can_press and session.shake.elapsed >= when:
                        session.press_shake(session.shake.letter)
                    event = session.tick(1 / 60, False, 'day')
                    frames += 1
                    if event == 'bite': break
                self.assertEqual(session.state, 'bite')
                self.assertAlmostEqual(session.shake.PROMPT_INTERVAL - session.shake.TARGET_TIME, .25)
                self.assertEqual(session.shake.PERFECT_WINDOW, .085)
                durations[rod['id']] = frames / 60
            with self.subTest(timing=timing):
                self.assertEqual(list(durations.values()), sorted(durations.values(), reverse=True))
                self.assertLess(durations['copper_rod'], durations['wooden_rod'] * .8)
                self.assertLess(durations['harbor_master_rod'], durations['wooden_rod'] * .7)
                self.assertLess(durations['abyssal_rod'], durations['wooden_rod'] / 3)

    def test_idle_time_cannot_create_bites_or_consume_bait(self):
        p = Progress(equipped_bait='worm', bait_quantities={'worm': 1})
        session = FishingSession(self.data, p, 'harbor_pier', 'day', random.Random(7))
        before_rng = session.rng.getstate()
        session.tick(.4, False, 'day')
        self.assertEqual(session.state, 'shaking')
        for _ in range(10): session.tick(1000, True, 'day')
        self.assertEqual(session.state, 'shaking')
        self.assertEqual(session.shake.hits, 0)
        self.assertEqual(session.rng.getstate(), before_rng)
        self.assertIsNone(session.species)
        self.assertEqual(p.bait_quantities['worm'], 1)
        self.assertFalse(session.hook())

    def test_random_single_letters_and_one_attempt_per_timed_beat(self):
        shake = ShakeSequence(200, random.Random(3))
        seen = set()
        for index in range(100):
            letter = shake.letter
            seen.add(letter)
            shake.tick(shake.TARGET_TIME)
            self.assertTrue(shake.press(letter.upper()))
            self.assertEqual(shake.hits, (index + 1) * 2)
            self.assertEqual(shake.rating, 'Perfect!')
            self.assertFalse(shake.press(letter))
            shake.tick(shake.PROMPT_INTERVAL)
            if not shake.complete: self.assertNotEqual(shake.letter, letter)
        self.assertEqual(seen, set('qwer'))
        self.assertTrue(shake.complete)
        self.assertFalse(shake.press(shake.letter))

    def test_final_prompt_creates_one_bite_and_consumes_one_bait(self):
        p = Progress(equipped_bait='worm', bait_quantities={'worm': 1})
        session = FishingSession(self.data, p, 'harbor_pier', 'day', random.Random(2))
        session.tick(.4, False, 'day')
        for index in range(math.ceil(session.shake.required / 2)):
            session.tick(session.shake.TARGET_TIME, False, 'day')
            self.assertTrue(session.press_shake(session.shake.letter))
            event = session.tick(session.shake.PROMPT_INTERVAL, False, 'day')
            if event is None:
                self.assertIsNone(event)
                self.assertEqual(p.bait_quantities['worm'], 1)
        self.assertEqual(event, 'bite')
        self.assertEqual(session.timer, 0)
        self.assertEqual(p.bait_quantities['worm'], 0)
        self.assertIsNone(p.equipped_bait)
        self.assertFalse(session.press_shake('q'))
        self.assertTrue(session.hook())
        self.assertEqual(session.reel.ready_remaining, 1)

    def test_letter_rng_and_wrong_answers_do_not_reroll_fish(self):
        catches = []
        for seed in (1, 99):
            session = FishingSession(self.data, Progress(), 'harbor_pier', 'day', random.Random(8))
            session.shake.rng.seed(seed)
            session.tick(.4, False, 'day')
            session.press_shake('z')
            for _ in range(2000):
                shake_session_input(session)
                session.tick(1 / 60, False, 'day')
                if session.state == 'bite': break
            self.assertEqual(session.state, 'bite')
            catches.append(session.catch)
        self.assertEqual(catches[0], catches[1])

    def test_perfect_timing_finishes_faster_than_good_early_or_late(self):
        counts, durations = [], []
        for rating in ('Perfect!', 'Good', 'Early', 'Late'):
            shake = ShakeSequence(4, random.Random(2))
            presses, duration = 0, 0
            for _ in range(8):
                when = {'Perfect!': shake.TARGET_TIME, 'Good': shake.TARGET_TIME - .15,
                        'Early': 0, 'Late': shake.PROMPT_INTERVAL - .01}[rating]
                shake.tick(when)
                duration += when
                self.assertTrue(shake.press(shake.letter))
                self.assertEqual(shake.rating, rating)
                self.assertFalse(shake.press(shake.letter))
                presses += 1
                if shake.complete: break
                remaining = shake.PROMPT_INTERVAL - when + .000001
                shake.tick(remaining)
                duration += remaining
            self.assertTrue(shake.complete)
            counts.append(presses)
            durations.append(duration)
        self.assertEqual(counts, [2, 4, 8, 8])
        self.assertTrue(all(durations[0] < value for value in durations[1:]))

    def test_each_prompt_randomizes_its_timing_without_shrinking_accuracy_windows(self):
        shake = ShakeSequence(100, random.Random(24))
        timings = []
        for _ in range(30):
            timings.append(shake.TARGET_TIME)
            self.assertGreaterEqual(shake.TARGET_TIME, .42)
            self.assertLessEqual(shake.TARGET_TIME, .72)
            self.assertAlmostEqual(shake.PROMPT_INTERVAL - shake.TARGET_TIME, .25)
            shake.tick(shake.TARGET_TIME)
            self.assertTrue(shake.in_perfect_window)
            self.assertTrue(shake.press(shake.letter))
            self.assertEqual(shake.rating, 'Perfect!')
            shake.tick(shake.PROMPT_INTERVAL)
        self.assertGreater(len(set(timings)), 25)


    def test_wrong_keys_do_not_award_progress_or_allow_a_second_attempt(self):
        shake = ShakeSequence(4, random.Random(2))
        letter = shake.letter
        self.assertFalse(shake.press('z'))
        self.assertEqual((shake.hits, shake.rating), (0, 'Wrong key'))
        self.assertFalse(shake.press(letter))
        shake.tick(shake.PROMPT_INTERVAL)
        self.assertNotEqual(shake.letter, letter)
        self.assertTrue(shake.can_press)


class ShakeInputTests(unittest.TestCase):
    def setUp(self):
        self.directory = tempfile.TemporaryDirectory()
        self.app = GameApp(Config(window_size=(480, 270), audio_enabled=False,
                                  save_path=Path(self.directory.name) / 'progress.json'))
        self.app.progress = Progress(player_x=645)
        self.app.states.reset(HarborState(self.app))
        self.press(pygame.K_f)
        self.fishing = self.app.states.current
        self.app.states.update(.4)
        self.assertEqual(self.fishing.session.state, 'shaking')

    def tearDown(self):
        self.app.close()
        self.directory.cleanup()

    def press(self, key, **extra):
        self.app.handle_events([pygame.event.Event(pygame.KEYDOWN, key=key, **extra)])

    def release(self, key):
        self.app.handle_events([pygame.event.Event(pygame.KEYUP, key=key)])

    def test_keyboard_repeat_wrong_key_and_underlying_world_are_isolated(self):
        shake = self.fishing.session.shake
        position = self.fishing.harbor.player.x
        key = pygame.key.key_code(shake.letter)
        self.press(key, repeat=True)
        self.assertEqual(shake.hits, 0)
        wrong = next(pygame.key.key_code(letter) for letter in shake.KEYS if letter != shake.letter)
        self.press(wrong)
        self.release(wrong)
        self.assertEqual(shake.hits, 0)
        self.app.states.update(shake.PROMPT_INTERVAL)
        self.app.states.update(shake.TARGET_TIME)
        key = pygame.key.key_code(shake.letter)
        self.press(key)
        self.assertEqual(shake.hits, 2)
        self.press(key)
        self.assertEqual(shake.hits, 2)
        self.release(key)
        self.assertIs(self.app.states.current, self.fishing)
        self.assertEqual(self.fishing.harbor.player.x, position)

    def test_mouse_prompts_cannot_be_spammed_and_completing_them_reaches_bite(self):
        shake = self.fishing.session.shake
        rect = self.fishing.shake_prompt_rect()
        click = pygame.event.Event(pygame.MOUSEBUTTONDOWN, button=1, pos=rect.center)
        self.app.handle_events([click, click, click])
        self.assertEqual(shake.hits, .5)
        for _ in range(2000):
            shake_input(self.app)
            self.app.states.update(1 / 60)
            if self.fishing.session.state == 'bite': break
        self.assertEqual(shake.hits, shake.required)
        self.assertEqual(self.fishing.session.state, 'bite')
        self.press(pygame.K_SPACE)
        self.assertEqual(self.fishing.session.state, 'reeling')

    def test_help_freezes_letter_cooldown_and_clock_then_resumes_input(self):
        shake = self.fishing.session.shake
        self.app.states.update(shake.TARGET_TIME)
        shake_input(self.app)
        before = (shake.letter, shake.hits, shake.elapsed, self.app.progress.time_minutes, shake.attempted)
        self.press(pygame.K_F1)
        self.app.states.update(10)
        self.assertEqual((shake.letter, shake.hits, shake.elapsed, self.app.progress.time_minutes, shake.attempted), before)
        self.press(pygame.K_F1)
        self.app.states.update(shake.PROMPT_INTERVAL)
        self.app.states.update(shake.TARGET_TIME)
        shake_input(self.app)
        self.assertEqual(shake.hits, before[1] + 2)

    def test_circular_prompt_ignores_clicks_in_the_square_corners(self):
        prompt = self.fishing.shake_prompt_rect()
        shake = self.fishing.session.shake
        corner = pygame.event.Event(pygame.MOUSEBUTTONDOWN, button=1, pos=prompt.topleft)
        self.app.handle_events([corner])
        self.assertFalse(shake.attempted)
        self.app.states.update(shake.TARGET_TIME)
        center = pygame.event.Event(pygame.MOUSEBUTTONDOWN, button=1, pos=prompt.center)
        self.app.handle_events([center])
        self.assertEqual(shake.rating, 'Perfect!')
        self.assertEqual(shake.hits, 2)

    def test_prompt_and_labels_stay_above_both_characters_at_edges(self):
        for character in ('boy', 'girl'):
            self.app.progress.character = character
            self.app.states.reset(HarborState(self.app))
            self.press(pygame.K_f)
            fishing = self.fishing = self.app.states.current
            self.app.states.update(.4)
            fishing.harbor.camera = 0
            for x in (12, 240, 468):
                fishing.harbor.player.x = x
                for facing in (-1, 1):
                    fishing.harbor.player.facing = facing
                    prompt = fishing.shake_prompt_rect()
                    for letter in 'QWER':
                        self.assertLessEqual(self.app.ui.heading.size(letter)[0], prompt.width - 12)
                    block = pygame.Rect(prompt.left - 32, prompt.top - 24, prompt.width + 64, prompt.height + 60)
                    self.assertTrue(pygame.Rect(0, 47, 480, 158).contains(block))
                    self.app.render()
