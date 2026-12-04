"""Gameplay integration and data-driven transaction/progression regressions."""
from collections import defaultdict
import copy
import os
from pathlib import Path
import random
import tempfile
import unittest
from unittest.mock import patch

os.environ["SDL_VIDEODRIVER"] = "dummy"
os.environ["SDL_AUDIODRIVER"] = "dummy"
os.environ["PYGAME_HIDE_SUPPORT_PROMPT"] = "1"
import pygame

from fih.app import GameApp
from fih.core.assets import AssetManager
from fih.core.config import Config
from fih.core.data import GameData
from fih.fishing.session import FishingSession
from fih.core.save import Progress
from fih.screens.harbor import HarborState
from fih.screens.fishing import FishingState
from fih.world.clock import WorldClock
from tests.helpers.fishing_pilot import shake_input, shake_session_input
from fih.gameplay.economy import Economy
from fih.screens.economy import EconomyState
from fih.gameplay.progression import Progression
from fih.screens.boss import BossState
from fih.bosses.encounter import Encounter, geometry, danger
from fih.fishing.rules import bite_distribution, roll_bite, sale_value


class RuleIntegrationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = GameData(AssetManager())

    def test_rng_capacity_locations_time_bait_and_pity(self):
        data = self.data
        rod = data.rods["wooden_rod"]
        rng = random.Random(4)
        for _ in range(500):
            catch = roll_bite(data.fish.values(), rod, None, "level_01", "harbor_pier", "day", rng=rng)
            self.assertLessEqual(catch["weight_kg"], 3)
            self.assertEqual(data.fish[catch["fish_id"]]["kind"], "regular")
        self.assertEqual(bite_distribution(data.fish.values(), rod, data.baits["mystic_bait"], "level_05", "regular_spot", "night"), [])
        master = data.rods["harbor_master_rod"]
        normal = dict((f["id"], p) for f, p in bite_distribution(data.fish.values(), master, None, "level_01", "harbor_pier", "day"))
        baited = dict((f["id"], p) for f, p in bite_distribution(data.fish.values(), master, data.baits["worm"], "level_01", "harbor_pier", "day"))
        self.assertAlmostEqual((baited["sardine"] / baited["anchovy"]) / (normal["sardine"] / normal["anchovy"]), 3)
        found = set(normal) - {"golden_koi"}
        pity = bite_distribution(data.fish.values(), master, None, "level_01", "harbor_pier", "day", found, 10)
        self.assertEqual([(f["id"], p) for f, p in pity], [("golden_koi", 1.0)])
        for fish in data.fish.values():
            if fish["kind"] == "regular" and fish["time"] != "any":
                for period in ("day", "night"):
                    entries = bite_distribution(data.fish.values(), data.rods["leviathan_rod"], data.baits["mystic_bait"], fish["level_id"], fish["spot_id"], period)
                    self.assertIn(fish['id'], {f['id'] for f, probability in entries})

    def test_bait_consumption_capture_and_idempotence(self):
        progress = Progress(bait_quantities={"worm": 1}, equipped_bait="worm")
        session = FishingSession(self.data, progress, "harbor_pier", "day", random.Random(2))
        self.assertEqual(progress.bait_quantities["worm"], 1)
        for _ in range(1000):
            shake_session_input(session)
            session.tick(1 / 60, False, "day")
            if session.state == "bite": break
        self.assertEqual(session.state, "bite")
        self.assertEqual(progress.bait_quantities["worm"], 0)
        self.assertIsNone(progress.equipped_bait)
        self.assertTrue(session.hook())
        for _ in range(5000):
            reel = session.reel
            held = reel.bar_y + reel.velocity * .2 > reel.fish_y
            session.tick(1 / 120, held, "day")
            if session.state in ("caught", "escaped"): break
        self.assertEqual(session.state, "caught")
        self.assertEqual(len(progress.inventory_fish), 1)
        session.tick(100, True, "day")
        self.assertEqual(len(progress.inventory_fish), 1)
        self.assertEqual(progress.discoveries[session.catch["fish_id"]], 1)

    def test_missed_hook_does_not_change_pity_or_discoveries(self):
        progress = Progress(duplicate_streak=7)
        session = FishingSession(self.data, progress, "harbor_pier", "day", random.Random(2))
        for _ in range(1000):
            shake_session_input(session)
            session.tick(1 / 60, False, "day")
            if session.state == "escaped": break
        self.assertEqual(session.state, "escaped")
        self.assertEqual(progress.discoveries, {})
        self.assertEqual(progress.duplicate_streak, 7)

    def test_clock_rollover_and_free_skip(self):
        p = Progress(time_minutes=1439)
        clock = WorldClock(p)
        clock.advance(2)
        self.assertEqual(p.day, 2)
        self.assertAlmostEqual(p.time_minutes, .6)
        clock.skip()
        self.assertEqual(clock.period, "day")
        clock.skip()
        self.assertEqual(clock.period, "night")
        self.assertEqual(p.gold, 0)

    def test_economy_transactions_equipment_bait_and_preserved_index(self):
        p = Progress(gold=1000, discoveries={"sardine": 1}, inventory_fish=[{"fish_id": "sardine", "weight_kg": .3}])
        economy = Economy(self.data, p, lambda progress: True)
        economy.buy_rod("copper_rod")
        remaining = 1000 - self.data.rods['copper_rod']['price_gold']
        self.assertEqual((p.gold, p.equipped_rod), (remaining, "copper_rod"))
        economy.buy_bait("worm", 5)
        economy.equip_bait("worm")
        self.assertEqual((p.gold, p.bait_quantities["worm"], p.equipped_bait), (remaining-25, 5, "worm"))
        economy.sell(0)
        self.assertEqual(p.gold, remaining-25+sale_value(self.data.fish['sardine'],.3))
        self.assertEqual(p.inventory_fish, [])
        self.assertEqual(p.discoveries, {"sardine": 1})
        before = copy.deepcopy(p)
        with self.assertRaises(ValueError): economy.buy_rod("abyssal_rod")
        with self.assertRaises(ValueError): economy.buy_bait("squid")
        self.assertEqual(p, before)
        economy.save = lambda progress: False
        with self.assertRaises(ValueError): economy.buy_bait("worm")
        self.assertEqual(p, before)

    def test_boss_gates_completion_reward_and_idempotence(self):
        p = Progress()
        rules = Progression(self.data, p, lambda progress: True)
        self.assertFalse(rules.boss_ready("ancient_catfish", "legendary_pier", "day"))
        p.owned_rods.append("harbor_master_rod")
        p.equipped_rod = "harbor_master_rod"
        p.discoveries = {f["id"]: 1 for f in self.data.regional_fish("level_01") if f["kind"] == "regular"}
        self.assertFalse(rules.boss_ready("ancient_catfish", "harbor_pier", "day"))
        self.assertTrue(rules.boss_ready("ancient_catfish", "legendary_pier", "day"))
        self.assertTrue(rules.capture_boss("ancient_catfish"))
        self.assertFalse(rules.capture_boss("ancient_catfish"))
        self.assertEqual(p.gold, self.data.bosses['ancient_catfish']['reward_gold'])
        self.assertEqual(p.unlocked_regions, ["level_01", "level_02"])
        p.validate(self.data)

    def test_boss_equipped_stats_and_line_break_ends_the_encounter(self):
        boss = self.data.bosses["ancient_catfish"]
        rod = dict(self.data.rods["harbor_master_rod"], resilience_pct=90, control_pct=80)
        encounter = Encounter(boss, rod=rod)
        encounter.damage()
        self.assertAlmostEqual(encounter.line, 100-boss['base_damage']*.1)
        encounter.elapsed = encounter.duration
        encounter.tick(.01)
        self.assertIs(encounter.reeling.rod, rod)
        encounter.state, encounter.line, encounter.invulnerable = "attack", 1, 0
        encounter.damage()
        self.assertEqual(encounter.state, 'escaped')
        encounter.tick(100, held=True)
        self.assertEqual(encounter.state, 'escaped')
        self.assertFalse(hasattr(encounter, 'retry'))

    def test_unique_boss_hazards_and_adjacent_grid_telegraphs(self):
        safe = [next(p for kind, p in geometry("grid", beat * 1.6, 0) if kind == "safe") for beat in range(13)]
        for previous, current in zip(safe, safe[1:]):
            self.assertEqual(abs(previous[0] - current[0]) / 109 + abs(previous[1] - current[1]) / 36, 1)
        self.assertTrue(danger("electric", 1.0, 0, 200, 50, True))
        self.assertFalse(danger("electric", 1.0, 0, 200, 50, False))
        self.assertTrue(danger("electric", 2.6, 0, 200, 50, False))
        self.assertFalse(danger("electric", 2.6, 0, 200, 50, True))
        self.assertEqual(geometry("charge", 0, 0)[0][0], "warn_rect")
        self.assertEqual(geometry("charge", 1, 0)[0][0], "charge_rect")
        self.assertEqual(geometry("pulse", 1, 0)[0][0], "ring")

    def test_final_gates_phases_and_one_time_leviathan_reward(self):
        p = Progress()
        rules = Progression(self.data, p, lambda progress: True)
        self.assertFalse(rules.boss_ready("abyssal_serpent", "final_arena", "day"))
        for region in list(self.data.levels.values())[:5]:
            p.current_region = region["id"]
            fish = self.data.fish[region["boss_id"]]
            p.owned_rods.append(fish["required_rod_id"])
            p.equipped_rod = fish["required_rod_id"]
            p.discoveries.update({f["id"]: 1 for f in self.data.regional_fish(region["id"]) if f["kind"] == "regular"})
            rules.capture_boss(fish["id"])
        p.current_region = "final_boss"
        self.assertTrue(rules.boss_ready("abyssal_serpent", "final_arena", "day"))
        self.assertTrue(rules.capture_boss("abyssal_serpent"))
        before = copy.deepcopy(p)
        self.assertFalse(rules.capture_boss("abyssal_serpent"))
        self.assertEqual(p, before)
        self.assertEqual(p.owned_rods.count("leviathan_rod"), 1)
        p.validate(self.data)
        e = Encounter(self.data.bosses["abyssal_serpent"])
        e.resistance = 50
        self.assertEqual(e.phase, 2)
        patterns = []
        for elapsed in (.2, 1.8, 3.4):
            e.elapsed = elapsed
            patterns.append(e.pattern)
        self.assertEqual(set(patterns), {"electric", "charge", "grid"})


class GameplayAppTests(unittest.TestCase):
    def setUp(self):
        self.directory = tempfile.TemporaryDirectory()
        self.app = GameApp(Config(window_size=(480, 270), audio_enabled=False,
                                  save_path=Path(self.directory.name) / "progress.json"))
        self.app.progress = Progress(player_x=645)
        self.app.states.replace(HarborState(self.app))
        pygame.event.clear()

    def tearDown(self):
        self.app.close()
        self.directory.cleanup()

    def press(self, key):
        self.app.handle_events([pygame.event.Event(pygame.KEYDOWN, key=key)])

    def tick(self, held=False, dt=1 / 60):
        shake_input(self.app)
        keys = defaultdict(bool, {pygame.K_SPACE: held, pygame.K_d: True})
        with patch("pygame.key.get_pressed", return_value=keys):
            self.app.states.update(dt)

    def hook_boss(self):
        if not self.app.states.current.using_rod:
            self.press(pygame.K_1)
        self.press(pygame.K_f)
        fishing = self.app.states.current
        self.assertIsInstance(fishing, FishingState)
        fishing.session.rng.seed(31)
        for _ in range(1000):
            self.tick()
            if fishing.session.state == 'bite': break
        self.assertEqual(fishing.session.species['rarity'], 'legendary')
        self.press(pygame.K_SPACE)
        self.assertIsInstance(self.app.states.current, BossState)
        return self.app.states.current

    def test_actual_fishing_input_isolation_capture_save_and_escape(self):
        harbor = self.app.states.current
        self.press(pygame.K_f)
        fishing = self.app.states.current
        self.assertIsInstance(fishing, FishingState)
        fishing.session.rng.seed(2)
        x = harbor.player.x
        self.press(pygame.K_m)
        self.press(pygame.K_e)
        for _ in range(1000):
            self.tick()
            if fishing.session.state == "bite": break
        self.assertEqual(harbor.player.x, x)
        self.press(pygame.K_SPACE)
        self.app.render()
        rect = fishing.panel.draw(self.app.canvas, fishing.session.reel, fishing.fish_image,
                                  harbor.player.screen_rect(harbor.camera), harbor.player.facing)
        self.assertFalse(rect.colliderect(harbor.player.screen_rect(harbor.camera)))
        catch_spy = patch.object(self.app.audio, "catch", wraps=self.app.audio.catch)
        catch_audio = catch_spy.start()
        self.addCleanup(catch_spy.stop)
        for _ in range(5000):
            reel = fishing.session.reel
            self.tick(reel.bar_y + reel.velocity * .2 > reel.fish_y, 1 / 120)
            if fishing.session.state in ("caught", "escaped"): break
        self.assertEqual(fishing.session.state, "caught")
        self.assertEqual(harbor.player.pose, "catch_success")
        self.assertEqual(harbor.player.frame_index, 0)
        self.assertTrue(fishing.showing_catch)
        with patch.object(self.app.ui, "label", wraps=self.app.ui.label) as labels:
            self.app.render()
        shown = [call.args[1] for call in labels.call_args_list]
        self.assertIn(fishing.session.species["name"], shown)
        self.assertIn(f"{fishing.session.catch['weight_kg']:.2f} kg", shown)
        self.assertIn(fishing.session.species['rarity'].title(), shown)
        self.assertIn(f'{fishing.session.catch_probability:.2%}', shown)
        self.assertFalse(any(line.startswith(('Caught:', 'Bite chance:')) for line in shown))
        self.press(pygame.K_SPACE)
        self.assertIs(self.app.states.current, fishing)
        self.press(pygame.K_F1)
        self.app.states.update(2)
        self.assertEqual(harbor.player.action_time, 0)
        self.press(pygame.K_F1)
        for _ in range(70): self.tick()
        self.assertFalse(fishing.showing_catch)
        with patch.object(self.app.ui, "label", wraps=self.app.ui.label) as labels:
            self.app.render()
        self.assertIn("New fish!", [call.args[1] for call in labels.call_args_list])
        catch_audio.assert_called_once_with(fishing.session.species["rarity"])
        self.assertEqual(harbor.player.frame_index, 1)
        self.assertEqual(len(self.app.saves.load().inventory_fish), 1)
        self.press(pygame.K_RETURN)
        self.assertIs(self.app.states.current, harbor)
        self.assertIsNone(harbor.player.action)
        self.press(pygame.K_f)
        fishing = self.app.states.current
        for _ in range(1000):
            self.tick()
            if fishing.session.state == "escaped": break
        self.assertEqual(fishing.session.state, "escaped")
        self.app.render()
        self.assertEqual(len(self.app.progress.inventory_fish), 1)

    def test_pull_reveal_uses_each_fish_sprite_and_stays_clear_of_hud_at_edges(self):
        self.press(pygame.K_f)
        fishing = self.app.states.current
        player = fishing.harbor.player
        for species in self.app.data.fish.values():
            if species["kind"] != "regular":
                continue
            fishing.fish_image = self.app.assets.image(species["sprite"])
            for facing, x in ((-1, 4), (1, 476)):
                player.facing, player.x = facing, x
                rect = player.screen_rect(0)
                for elapsed in (0, .4, .95):
                    with self.subTest(fish=species["id"], facing=facing, elapsed=elapsed):
                        player.action_time = elapsed
                        surface = pygame.Surface((480, 270), pygame.SRCALPHA)
                        revealed = fishing.draw_catch_reveal(surface, rect, (rect.centerx, rect.top))
                        self.assertTrue(pygame.Rect(4, 94, 472, 105).contains(revealed))
                        # The original asset's opaque pixels must appear intact.
                        for px in range(fishing.fish_image.get_width()):
                            for py in range(fishing.fish_image.get_height()):
                                color = fishing.fish_image.get_at((px, py))
                                if color.a == 255:
                                    self.assertEqual(surface.get_at((revealed.x + px, revealed.y + py)), color)

    def test_inventory_shops_scroll_and_hotbar_excludes_bait(self):
        p = self.app.progress
        p.gold = 1000
        p.inventory_fish = [{"fish_id": "sardine", "weight_kg": .3} for _ in range(20)]
        harbor = self.app.states.current
        harbor.refresh_hotbar()
        self.assertEqual(len(harbor.hotbar), 7)
        self.assertEqual([item[0] for item in harbor.hotbar[:3]], ['rod', 'bag', 'index'])
        self.press(pygame.K_BACKQUOTE)
        from fih.screens.fish_inventory import FishInventoryState
        self.assertIsInstance(self.app.states.current, FishInventoryState)
        self.press(pygame.K_END)
        self.assertEqual(self.app.states.current.selected, 19)
        self.app.render()
        self.press(pygame.K_BACKQUOTE)
        for mode in ("rods", "bait", "sell"):
            self.app.states.push(EconomyState(self.app, mode))
            if mode == "rods": self.press(pygame.K_DOWN)
            self.press(pygame.K_RETURN)
            self.app.render()
            self.press(pygame.K_ESCAPE)
        self.assertEqual(p.equipped_rod, "copper_rod")
        self.assertEqual(p.bait_quantities["worm"], 1)
        self.assertEqual(len(p.inventory_fish), 19)
        self.assertEqual(self.app.saves.load().gold, p.gold)

    def test_index_silhouettes_hints_and_boss_ui(self):
        self.press(pygame.K_b)
        self.app.render()
        self.assertTrue(self.app.states.current.rows[0]['description'].startswith('Clue\n'))
        legendary_hint = self.app.states.current.rows[-1]['description']
        self.assertTrue(legendary_hint.startswith('Clue\n'))
        self.assertNotIn('Preferred bait:', legendary_hint)
        self.app.progress.discoveries['sardine'] = 1
        self.app.states.current.rebuild()
        self.assertIn('Preferred time:', self.app.states.current.rows[0]['description'])
        self.assertIn('Preferred season:', self.app.states.current.rows[0]['description'])
        self.press(pygame.K_b)
        harbor = self.app.states.current
        p = self.app.progress
        p.owned_rods.append("harbor_master_rod")
        p.equipped_rod = "harbor_master_rod"
        p.discoveries = {f["id"]: 1 for f in self.app.data.regional_fish("level_01") if f["kind"] == "regular"}
        harbor.player.x = 732
        boss = self.hook_boss()
        self.app.render()
        boss.encounter.elapsed = boss.encounter.duration
        self.tick()
        self.app.render()
        self.assertEqual(boss.encounter.state, "reel")
        before = boss.encounter.reeling.progress
        self.press(pygame.K_ESCAPE)
        self.tick()
        self.assertEqual(boss.encounter.reeling.progress, before)

    def test_region_travel_revisit_and_failed_save_rollback(self):
        p = self.app.progress
        p.owned_rods.append("harbor_master_rod")
        p.equipped_rod = "harbor_master_rod"
        p.discoveries = {f["id"]: 1 for f in self.app.data.regional_fish("level_01") if f["kind"] == "regular"}
        Progression(self.app.data, p, self.app.saves.save).capture_boss("ancient_catfish")
        self.app.travel("level_02")
        self.assertEqual(self.app.world.map["name"], "Banago Coast")
        self.app.render()
        with self.assertRaises(ValueError): self.app.travel("level_03")
        with patch.object(self.app.saves, "save", return_value=False):
            with self.assertRaises(ValueError): self.app.travel("level_01")
        self.assertEqual(p.current_region, "level_02")
        self.app.travel("level_01")
        self.assertEqual(p.discoveries["ancient_catfish"], 1)

    def test_completed_final_save_continues_to_shore_without_duplicate_reward(self):
        from fih.screens.abyss import AbyssState
        from fih.screens.main_menu import MainMenuState
        p = self.app.progress
        p.discoveries = {f: 1 for f in self.app.data.fish}
        p.completed_regions = list(self.app.data.levels)[:5]
        p.unlocked_regions = list(self.app.data.levels)
        p.captured_bosses = list(self.app.data.bosses)
        p.owned_rods += ["abyssal_rod", "leviathan_rod"]
        p.equipped_rod = "abyssal_rod"
        p.current_region = "final_boss"
        self.assertTrue(self.app.saves.save(p))
        self.app.states.reset(MainMenuState(self.app))
        self.press(pygame.K_RETURN)
        self.assertIsInstance(self.app.states.current, AbyssState)
        self.assertEqual(self.app.progress.owned_rods.count("leviathan_rod"), 1)
        self.app.render()
        self.press(pygame.K_ESCAPE)
        self.app.states.current.to_menu()
        self.assertIsInstance(self.app.states.current, MainMenuState)
        self.press(pygame.K_RETURN)
        self.assertIsInstance(self.app.states.current, AbyssState)

    def test_final_reward_save_failure_retries_into_victory(self):
        from fih.screens.abyss import AbyssState, VictoryState
        p = self.app.progress
        p.discoveries = {f["id"]: 1 for f in self.app.data.fish.values() if f["kind"] != "final_boss"}
        p.completed_regions = list(self.app.data.levels)[:5]
        p.unlocked_regions = list(self.app.data.levels)
        p.captured_bosses = list(self.app.data.bosses)[:5]
        p.owned_rods.append("abyssal_rod")
        p.equipped_rod, p.current_region = "abyssal_rod", "final_boss"
        self.app.states.reset(AbyssState(self.app))
        self.assertIsInstance(self.app.states.current, AbyssState)
        boss = self.hook_boss()
        boss.progression.save = lambda progress: False
        boss.encounter.state = "captured"
        self.tick()
        self.assertFalse(boss.rewarded)
        self.assertNotIn("leviathan_rod", p.owned_rods)
        boss.progression.save = self.app.saves.save
        self.assertTrue(self.app.save_progress())
        self.assertEqual(p.owned_rods.count("leviathan_rod"), 1)
        self.press(pygame.K_RETURN)
        self.app.states.update(2)
        self.press(pygame.K_RETURN)
        from fih.screens.ending import EndingState
        self.assertIsInstance(self.app.states.current, EndingState)
        self.press(pygame.K_ESCAPE)
        self.assertIsInstance(self.app.states.current, VictoryState)
        self.assertEqual(p.owned_rods.count("leviathan_rod"), 1)

    def test_frame_limited_checks_report_save_failure_without_looping(self):
        with patch.object(self.app.saves, "save", return_value=False):
            with self.assertLogs("fih.app", level="ERROR"):
                with self.assertRaises(OSError): self.app.run(max_frames=1)

    def test_fishing_rod_mirroring_is_cached_and_pause_retains_action(self):
        harbor = self.app.states.current
        harbor.player.facing = -1
        self.press(pygame.K_f)
        fishing = self.app.states.current
        self.app.render()
        with patch("pygame.transform.flip", side_effect=AssertionError("Per-frame rod flip")):
            for _ in range(20):
                self.tick()
                self.app.render()
        action, time = harbor.player.action, harbor.player.action_time
        self.press(pygame.K_ESCAPE)
        self.tick()
        self.assertEqual((harbor.player.action, harbor.player.action_time), (action, time))
        self.press(pygame.K_ESCAPE)
        self.assertIs(self.app.states.current, fishing)

    def test_sound_controls_and_all_help_pages(self):
        from fih.screens.overlays import SoundState, ControlsState
        self.app.states.push(SoundState(self.app))
        with patch.object(self.app.audio, "catch") as preview:
            for rarity in self.app.audio.CATCH_SOUNDS:
                self.press(pygame.K_t)
                preview.assert_called_with(rarity)
        self.press(pygame.K_LEFT)
        self.assertAlmostEqual(self.app.audio.master_volume, .9)
        self.press(pygame.K_SPACE)
        self.assertEqual(self.app.audio.master_volume, 0)
        self.press(pygame.K_SPACE)
        self.assertAlmostEqual(self.app.audio.master_volume, .9)
        self.app.render()
        self.press(pygame.K_ESCAPE)
        self.app.states.push(ControlsState(self.app))
        for page in range(3):
            self.assertEqual(self.app.states.current.page, page)
            self.app.render()
            self.press(pygame.K_TAB)


if __name__ == "__main__":
    unittest.main()
