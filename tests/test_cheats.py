"""Hidden commands must preserve valid progress and use the real boss rules."""
from copy import deepcopy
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
from fih.gameplay.cheats import BOSS_CODES
from fih.core.config import Config, ROOT
from fih.core.save import Progress
from fih.screens.boss import BossState
from fih.screens.cheats import CheatState
from fih.screens.harbor import HarborState
from fih.screens.overlays import ControlsState, PauseState, MessageState


class CheatTests(unittest.TestCase):
    def setUp(self):
        self.directory = tempfile.TemporaryDirectory()
        self.config = Config(audio_enabled=False, window_size=(480, 270),
                             save_path=Path(self.directory.name)/'progress.json')
        self.app = GameApp(self.config)

    def tearDown(self):
        self.app.close()
        self.directory.cleanup()

    def start(self):
        self.app.progress = Progress(gold=37, character='girl')
        self.app.states.reset(HarborState(self.app))

    def press(self, key, **kwargs):
        self.app.handle_events([pygame.event.Event(pygame.KEYDOWN, key=key, **kwargs)])

    def type_code(self, text):
        self.app.handle_events([pygame.event.Event(pygame.TEXTINPUT, text=text)])

    def test_secret_entry_is_hidden_and_only_available_in_an_adventure(self):
        title = self.app.states.current
        self.press(pygame.K_F2)
        self.assertIs(self.app.states.current, title)
        self.start()
        shore = self.app.states.current
        self.press(pygame.K_F2)
        self.assertIsInstance(self.app.states.current, CheatState)
        clock = self.app.progress.time_minutes
        self.app.states.update(2)
        self.assertEqual(self.app.progress.time_minutes, clock)
        self.press(pygame.K_F2, repeat=True)
        self.assertIsInstance(self.app.states.current, CheatState)
        self.press(pygame.K_ESCAPE)
        self.assertIs(self.app.states.current, shore)
        self.app.states.push(PauseState(self.app))
        self.assertFalse(any('cheat' in item.label.lower() for item in self.app.states.current.menu.items))
        controls = ControlsState(self.app)
        controls.draw(self.app.canvas)
        readme = (ROOT/'README.md').read_text(encoding='utf-8')
        for code in ('BALIKPASSION', *BOSS_CODES):
            self.assertNotIn(code, readme)

    def test_balikpassion_unlocks_everything_in_place_and_adds_one_million(self):
        self.start()
        p = self.app.progress
        p.discoveries['sardine'] = 8
        p.bait_quantities['worm'] = 250
        catch = {'fish_id': 'sardine', 'weight_kg': .3, 'favorite': True}
        p.inventory_fish.append(catch)
        self.press(pygame.K_F2)
        self.type_code('balikpassion')
        self.app.render()
        self.press(pygame.K_RETURN)
        self.assertIsInstance(self.app.states.current, MessageState)
        self.assertEqual(self.app.progress.current_region, 'level_01')
        self.assertFalse(self.app.progress.ending_seen)
        p = self.app.progress
        self.assertEqual(p.gold, 1_000_037)
        self.assertEqual(p.character, 'girl')
        self.assertEqual(p.discoveries['sardine'], 8)
        self.assertIn(catch, p.inventory_fish)
        self.assertEqual(p.bait_quantities['worm'], 250)
        self.assertTrue(all(q >= 100 for q in p.bait_quantities.values()))
        self.assertEqual(set(p.discoveries), set(self.app.data.fish))
        self.assertEqual(set(p.owned_rods), set(self.app.data.rods))
        self.assertEqual(set(p.captured_bosses), set(self.app.data.bosses))
        self.assertEqual(p.unlocked_regions, list(self.app.data.levels))
        self.assertEqual(p.completed_regions, list(self.app.data.levels)[:-1])
        self.assertEqual(p.equipped_rod, 'leviathan_rod')
        self.assertEqual(self.app.saves.load(), p)
        self.app.render()
        self.app.apply_cheat('BALIKPASSION')
        self.assertEqual(self.app.progress.gold, 2_000_037)
        self.assertEqual(len([c for c in self.app.progress.inventory_fish
                              if c['fish_id'] in self.app.data.bosses]), 6)
        self.app.close()
        self.app = GameApp(self.config)
        self.press(pygame.K_RETURN)
        self.assertIsInstance(self.app.states.current, HarborState)
        self.assertEqual(self.app.progress.gold, 2_000_037)

    def test_each_island_code_starts_a_real_winnable_boss_and_valid_save(self):
        for code, region in BOSS_CODES.items():
            with self.subTest(code=code):
                self.start()
                self.app.apply_cheat(code)
                fight = self.app.states.current
                self.assertIsInstance(fight, BossState)
                self.assertEqual(self.app.progress.current_region, region)
                self.assertEqual(fight.boss_id, self.app.data.levels[region]['boss_id'])
                self.assertEqual(self.app.progress.gold, 37)
                self.assertEqual(self.app.saves.load(), self.app.progress)
                self.app.render()
                self.app.states.update(1/60)
                fight.encounter.state = 'captured'
                fight.award()
                self.assertTrue(fight.rewarded, fight.notice)
                self.assertIn(fight.boss_id, self.app.saves.load().captured_bosses)
                fight.confirm()
                self.app.render()

    def test_boss_without_suffix_uses_current_island_and_can_be_cancelled(self):
        self.start()
        self.app.apply_cheat('BOSSPATAG')
        self.press(pygame.K_q)
        self.assertIsInstance(self.app.states.current, HarborState)
        self.app.apply_cheat('BOSS')
        self.assertEqual(self.app.states.current.boss_id, 'thunder_eel')
        self.press(pygame.K_q)
        self.assertEqual(self.app.progress.current_region, 'level_04')

    def test_invalid_code_and_editing_do_not_mutate_the_adventure(self):
        self.start()
        original = deepcopy(self.app.progress.to_dict())
        self.press(pygame.K_F2)
        self.type_code('NOPE')
        self.press(pygame.K_RETURN)
        self.assertIsInstance(self.app.states.current, CheatState)
        self.assertEqual(self.app.progress.to_dict(), original)
        self.assertFalse(self.config.save_path.exists())
        for _ in range(4):
            self.press(pygame.K_BACKSPACE)
        self.type_code('BOSSBALARING')
        self.press(pygame.K_RETURN)
        self.assertIsInstance(self.app.states.current, BossState)
        self.assertTrue(all(' ' not in code for code in BOSS_CODES))

    def test_failed_save_applies_no_unlocks_money_or_state_changes(self):
        self.start()
        original = deepcopy(self.app.progress.to_dict())
        with patch.object(self.app.saves, 'save', side_effect=[True, False]):
            with self.assertRaisesRegex(ValueError, 'Code was not applied'):
                self.app.apply_cheat('BALIKPASSION')
        self.assertEqual(self.app.progress.to_dict(), original)
        self.assertIsInstance(self.app.states.current, HarborState)

    def test_cheat_overlay_during_fishing_does_not_spend_bait_or_advance_line(self):
        self.start()
        shore = self.app.states.current
        shore.player.x = self.app.progress.player_x = 645
        self.press(pygame.K_f)
        fishing = self.app.states.current
        self.assertTrue(hasattr(fishing, 'session'))
        before = (fishing.session.state, fishing.session.timer)
        self.press(pygame.K_F2)
        self.app.states.update(3)
        self.assertEqual((fishing.session.state, fishing.session.timer), before)
        self.press(pygame.K_ESCAPE)
        self.assertIs(self.app.states.current, fishing)
        self.press(pygame.K_F2)
        self.type_code('BOSS')
        self.press(pygame.K_RETURN)
        self.assertIsInstance(self.app.states.current, BossState)


if __name__ == '__main__':
    unittest.main()
