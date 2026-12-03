"""Readable font metrics, bounded controls and actual mouse-based shop actions."""
import copy
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from types import SimpleNamespace

os.environ["SDL_VIDEODRIVER"] = "dummy"
os.environ["SDL_AUDIODRIVER"] = "dummy"
os.environ["PYGAME_HIDE_SUPPORT_PROMPT"] = "1"
import pygame

from fih.app import GameApp
from fih.core.config import Config
from fih.core.save import Progress
from fih.screens.harbor import HarborState
from fih.screens.economy import EconomyState
from fih.screens.index import FishIndexState
from fih.screens.dialogue import DialogueState
from fih.screens.overlays import ControlsState, SoundState, CreditsState, MessageState
from fih.screens.sea_chart import SeaChartState
from fih.ui.widgets import ScrollText, INK
from tests.helpers.fishing_pilot import shake_input
from tests.helpers.legendary_fixture import prepared_progress
from fih.ui.components import text


class ReadabilityTests(unittest.TestCase):
    def setUp(self):
        self.directory = tempfile.TemporaryDirectory()
        self.app = GameApp(Config(window_size=(480, 270), audio_enabled=False,
                                  save_path=Path(self.directory.name) / "progress.json"))
        self.app.progress = Progress(gold=300)
        self.app.states.replace(HarborState(self.app))
        pygame.event.clear()

    def tearDown(self):
        self.app.close()
        self.directory.cleanup()

    def click(self, rect):
        self.app.handle_events([pygame.event.Event(pygame.MOUSEBUTTONDOWN, button=1, pos=rect.center)])

    def press(self, key):
        self.app.handle_events([pygame.event.Event(pygame.KEYDOWN, key=key)])

    def test_font_heights_and_all_species_equipment_names_fit(self):
        ui = self.app.ui
        self.assertGreaterEqual(ui.small.get_height(), 12)
        self.assertGreaterEqual(ui.body.get_height(), 16)
        # Native bitmap capitals preserve eight solid rows even in captions.
        self.assertGreaterEqual(ui.caption.render('H', False, INK).get_bounding_rect().height, 8)
        for name in [r["name"] for r in self.app.data.rods.values()] + [f["name"] for f in self.app.data.fish.values()] + ["Undiscovered fish"]:
            with self.subTest(name=name):
                self.assertLessEqual(ui.body.size(name)[0], 158)
        for region in self.app.data.levels.values():
            if region["id"] != "final_boss": self.assertLessEqual(ui.body.size(region["name"])[0], 138)

    def test_text_has_solid_pixel_edges_in_labels_paragraphs_and_reel(self):
        def assert_crisp(surface):
            # Smoothing creates partially transparent edge pixels that blur at 3x.
            alpha = set(pygame.image.tobytes(surface, "RGBA")[3::4])
            self.assertEqual(alpha, {0, 255})

        for font in (self.app.ui.bait, self.app.ui.prompt, self.app.ui.caption, self.app.ui.small, self.app.ui.body,
                     self.app.ui.heading, self.app.ui.title):
            with self.subTest(height=font.get_height()):
                surface = pygame.Surface((400, 50), pygame.SRCALPHA)
                text(surface, "Fish / Index / Hunt 123%", (0, 0), font=font)
                assert_crisp(surface)
        paragraph = ScrollText("Fishing advice and rewards.", (0, 0, 200, 80),
                               self.app.ui.body, INK)
        for line in paragraph.images:
            assert_crisp(line)
        reel = SimpleNamespace(bar_height=30, bar_y=62, fish_y=62, progress=73)
        self.app.reeling_panel.draw(self.app.canvas, reel, position=(10, 10))
        assert_crisp(self.app.reeling_panel.percentages[73])

    def test_clickable_rod_and_bait_actions_preserve_transactions(self):
        self.app.progress.gold = self.app.data.rods['copper_rod']['price_gold'] + 50
        rods = EconomyState(self.app, "rods")
        self.app.states.push(rods)
        self.press(pygame.K_DOWN)
        self.click(rods.action_buttons()[0][0])
        self.assertEqual(self.app.progress.equipped_rod, "copper_rod")
        self.assertEqual(self.app.progress.gold, 50)
        self.click(rods.action_buttons()[-1][0])
        bait = EconomyState(self.app, "bait")
        self.app.states.push(bait)
        self.click(bait.action_buttons()[0][0])
        self.click(bait.action_buttons()[1][0])
        self.assertEqual(self.app.progress.equipped_bait, "worm")
        self.click(bait.action_buttons()[2][0])
        self.assertEqual(self.app.progress.bait_quantities["worm"], 6)
        self.assertEqual(self.app.progress.gold, 20)
        self.click(bait.action_buttons()[3][0])
        self.assertIsNone(self.app.progress.equipped_bait)
        self.press(pygame.K_END)
        before = self.app.progress.gold
        self.assertFalse(bait.action_buttons()[0][-1])
        self.click(bait.action_buttons()[0][0])
        self.assertEqual(self.app.progress.gold, before)
        self.assertIn("Need 35 G", bait.notice)

    def test_mouse_sell_all_preserves_discoveries(self):
        p = self.app.progress
        p.discoveries = {"sardine": 2}
        p.inventory_fish = [{"fish_id": "sardine", "weight_kg": .3} for _ in range(2)]
        screen = EconomyState(self.app, "sell")
        self.app.states.push(screen)
        self.click(screen.action_buttons()[1][0])
        self.assertEqual(p.gold,300)
        self.assertEqual(len(p.inventory_fish),2)
        self.click(self.app.states.current.menu.rects[1])
        from fih.fishing.rules import sale_value
        self.assertEqual(p.gold,300+2*sale_value(self.app.data.fish['sardine'],.3))
        self.assertEqual(p.discoveries, {"sardine": 2})
        self.assertFalse(p.inventory_fish)

    def test_bait_shops_show_only_regional_stock_even_without_gold(self):
        stock = list(self.app.data.baits)
        for region, count in zip(list(self.app.data.levels)[:-1], (6, 9, 11, 13, 14)):
            with self.subTest(region=region):
                p = self.app.progress = prepared_progress(self.app.data, region)
                p.gold = 0
                self.app.states.reset(HarborState(self.app))
                screen = EconomyState(self.app, 'bait')
                self.app.states.push(screen)
                before = copy.deepcopy(p.to_dict())
                self.assertEqual([row['id'] for row in screen.rows], stock[:count])
                self.assertTrue(all(not row.get('locked') for row in screen.rows))
                self.press(pygame.K_END)
                self.assertEqual(screen.selected, count - 1)
                self.assertIn('Need ', screen.footer_text())
                self.assertFalse(screen.action_buttons()[0][-1])
                self.app.render()
                self.press(pygame.K_DOWN)
                self.assertEqual(screen.selected, count - 1)
                self.assertEqual(p.to_dict(), before)
        self.assertFalse(self.app.config.save_path.exists())

    def test_returning_to_earlier_shop_hides_later_bait_but_bag_preserves_it(self):
        from fih.screens.bag import BagState
        p = self.app.progress = prepared_progress(self.app.data, 'level_04')
        p.current_region = 'level_01'
        p.bait_quantities['mystic_bait'] = 3
        p.equipped_bait = 'mystic_bait'
        p.gold = 1266
        self.app.states.reset(HarborState(self.app))
        screen = EconomyState(self.app, 'bait')
        self.assertNotIn('mystic_bait', [row['id'] for row in screen.rows])
        before = copy.deepcopy(p.to_dict())
        with self.assertRaisesRegex(ValueError, 'Level 4'):
            screen.service.buy_bait('mystic_bait')
        self.assertEqual(p.to_dict(), before)
        bag = BagState(self.app)
        bag.switch_tab('bait')
        self.assertIn('mystic_bait', [row['id'] for row in bag.rows])
        self.assertEqual((p.bait_quantities['mystic_bait'], p.equipped_bait), (3, 'mystic_bait'))

    def test_mystic_bait_purchases_and_equips_in_level_four_with_save_rollback(self):
        p = self.app.progress = prepared_progress(self.app.data, 'level_04')
        p.gold = 1266
        self.app.states.reset(HarborState(self.app))
        screen = EconomyState(self.app, 'bait')
        self.app.states.push(screen)
        self.press(pygame.K_END)
        self.assertFalse(screen.rows[screen.selected]['locked'])
        self.assertTrue(screen.action_buttons()[2][-1])
        self.click(screen.action_buttons()[2][0])
        self.assertEqual((p.gold, p.bait_quantities['mystic_bait']),
                         (1266-5*self.app.data.baits['mystic_bait']['price_gold'], 5))
        self.click(screen.action_buttons()[1][0])
        self.assertEqual(self.app.saves.load().equipped_bait, 'mystic_bait')
        before = copy.deepcopy(p.to_dict())
        saved = self.app.config.save_path.read_bytes()
        with patch.object(screen.service, 'save', return_value=False):
            self.click(screen.action_buttons()[0][0])
        self.assertIn('Nothing was charged', screen.notice)
        self.assertEqual(p.to_dict(), before)
        self.assertEqual(self.app.config.save_path.read_bytes(), saved)

    def test_bait_shop_distinguishes_insufficient_gold_from_level_lock(self):
        p = self.app.progress = prepared_progress(self.app.data, 'level_04')
        price = self.app.data.baits['mystic_bait']['price_gold']
        p.gold = price-1
        self.app.states.reset(HarborState(self.app))
        screen = EconomyState(self.app, 'bait')
        self.app.states.push(screen)
        self.press(pygame.K_END)
        self.assertIn(f'Need {price} G', screen.footer_text())
        self.assertNotIn('Level', screen.footer_text())
        self.click(screen.action_buttons()[0][0])
        self.assertEqual(screen.notice, f'Need {price} G for 1 Mystic Bait; you have {price-1} G.')
        p.gold = price*5-1
        self.click(screen.action_buttons()[2][0])
        self.assertEqual(screen.notice, f'Need {price*5} G for 5 Mystic Bait; you have {price*5-1} G.')
        self.assertEqual(p.gold, price*5-1)
        self.assertEqual(p.bait_quantities.get('mystic_bait', 0), 0)

    def test_detail_wheel_and_scrollbar_do_not_change_selected_item(self):
        screen = EconomyState(self.app, "bait")
        screen.rows[0]["description"] = "Read these details. " * 100 + " LAST_WORD"
        screen.refresh_description()
        self.app.states.push(screen)
        with patch("pygame.mouse.get_pos", return_value=screen.detail_rect.center):
            self.app.handle_events([pygame.event.Event(pygame.MOUSEWHEEL, y=-1)])
        self.assertEqual(screen.selected, 0)
        self.assertGreater(screen.description.offset, 0)
        self.click(pygame.Rect(screen.description.scrollbar_rect.x, screen.description.scrollbar_rect.bottom - 2, 4, 2))
        self.assertEqual(screen.description.offset, screen.description.max_offset)
        self.assertIn("LAST_WORD", screen.description.lines[-1])

    def test_action_rectangles_do_not_overlap_content_or_each_other(self):
        outer = pygame.Rect(12, 10, 456, 250)
        for screen in [EconomyState(self.app, mode) for mode in ("inventory", "rods", "bait", "sell")] + [FishIndexState(self.app)]:
            with self.subTest(mode=screen.mode):
                rectangles = [item[0] for item in screen.action_buttons()]
                for index, rect in enumerate(rectangles):
                    self.assertTrue(outer.contains(rect))
                    font=self.app.ui.small if screen.COMPACT_ROWS else self.app.ui.body
                    self.assertGreaterEqual(rect.height, font.get_height() + 8)
                    self.assertFalse(rect.colliderect(screen.detail_rect))
                    for other in rectangles[index + 1:]: self.assertFalse(rect.colliderect(other))
                for rect, label, action, enabled in screen.action_buttons():
                    self.assertLessEqual(font.size(label)[0], rect.width - 12)
                self.app.states.push(screen)
                self.app.render()
                self.app.states.pop()

    def test_mouse_help_sound_index_and_chart_navigation(self):
        controls = ControlsState(self.app)
        self.app.states.push(controls)
        self.click(controls.next_rect)
        self.assertEqual(controls.page, 1)
        self.click(controls.prev_rect)
        self.assertEqual(controls.page, 0)
        self.press(pygame.K_ESCAPE)
        sound = SoundState(self.app)
        self.app.states.push(sound)
        self.click(sound.minus_rect)
        self.assertAlmostEqual(self.app.audio.master_volume, .9)
        self.click(sound.mute_rect)
        self.assertEqual(self.app.audio.master_volume, 0)
        self.click(sound.mute_rect)
        self.assertAlmostEqual(self.app.audio.master_volume, .9)
        self.click(sound.preview_rect)
        self.assertEqual(sound.last_preview, "common")
        self.press(pygame.K_ESCAPE)
        index = FishIndexState(self.app)
        self.app.states.push(index)
        self.click(index.action_buttons()[0][0])
        self.assertEqual(index.scope, 'all')
        self.assertTrue(index.island_list)
        self.assertEqual(index.rows[1]['name'], '???')
        self.press(pygame.K_ESCAPE)
        chart = SeaChartState(self.app)
        self.app.states.push(chart)
        self.click(chart.back_rect)
        self.assertIsInstance(self.app.states.current, HarborState)

    def test_long_information_dialogue_and_credits_remain_accessible(self):
        screens = [MessageState(self.app, "Information", "Many useful details. " * 100 + " LAST_WORD"),
                   DialogueState(self.app, "harbor_guide", "Harbor guide", "Fishing advice. " * 100 + " LAST_WORD"),
                   CreditsState(self.app)]
        for screen in screens:
            self.app.states.push(screen)
            self.assertGreater(screen.content.max_offset, 0)
            self.press(pygame.K_END)
            self.assertEqual(screen.content.offset, screen.content.max_offset)
            self.assertLess(screen.content.rect.bottom, screen.menu.rects[0].top)
            self.app.render()
            self.press(pygame.K_ESCAPE)

    def test_f1_help_freezes_fishing_and_returns_to_same_action(self):
        harbor = self.app.states.current
        harbor.player.x = self.app.progress.player_x = 645
        self.press(pygame.K_f)
        fishing = self.app.states.current
        before = (fishing.session.state, fishing.session.timer, harbor.player.action_time)
        self.press(pygame.K_F1)
        self.assertIsInstance(self.app.states.current, ControlsState)
        self.app.states.update(1)
        self.assertEqual((fishing.session.state, fishing.session.timer, harbor.player.action_time), before)
        self.press(pygame.K_F1)
        self.assertIs(self.app.states.current, fishing)

    def test_mouse_hotbar_and_inventory_shortcut(self):
        harbor = self.app.states.current
        self.app.progress.owned_rods.append("copper_rod")
        harbor.refresh_hotbar()
        self.click(harbor.hotbar_slot_rect(1))
        self.assertEqual(self.app.progress.equipped_rod, "wooden_rod")
        self.assertEqual([item[1] for item in harbor.hotbar if item and item[0] == 'rod'], ['wooden_rod'])
        self.assertIsInstance(self.app.states.current, EconomyState)
        self.press(pygame.K_DOWN)
        self.press(pygame.K_RETURN)
        self.press(pygame.K_ESCAPE)
        self.assertEqual(harbor.selected_slot, 0)
        self.assertEqual(harbor.hotbar[0][1], "copper_rod")
        self.assertEqual([item[1] for item in harbor.hotbar if item and item[0] == 'rod'], ['copper_rod'])

    def test_compact_hotbar_and_inventory_text_have_separate_bounds(self):
        harbor = self.app.states.current
        self.assertLess(harbor.HOTBAR_RECT.width * harbor.HOTBAR_RECT.height, 260 * 44)
        self.app.progress.inventory_fish = [{'fish_id': 'sardine', 'weight_kg': .3}]
        harbor.refresh_hotbar()
        self.assertLess(harbor.inventory_rect.bottom, harbor.HOTBAR_RECT.top)
        surface = pygame.Surface((480, 270), pygame.SRCALPHA)
        harbor.draw_hud(surface)
        for point in (harbor.inventory_rect.topleft,
                      (harbor.inventory_rect.right - 1, harbor.inventory_rect.bottom - 1)):
            self.assertEqual(surface.get_at(point).a, 0)
        for index in range(7):
            rect = harbor.hotbar_slot_rect(index)
            self.assertEqual(rect.width, rect.height)
            self.assertTrue(harbor.HOTBAR_RECT.contains(rect))
            number_bottom = rect.y + 1 + self.app.ui.prompt.get_height()
            if index < len(harbor.hotbar) and harbor.hotbar[index] is not None:
                image_rect = harbor.hotbar[index][2].get_rect(center=(rect.centerx, rect.y + (21 if harbor.hotbar[index][0]=='fish' else 20)))
                self.assertLessEqual(number_bottom, image_rect.top)
                self.assertTrue(rect.inflate(-2, -2).contains(image_rect))
            for other in range(index + 1, 7):
                self.assertFalse(rect.colliderect(harbor.hotbar_slot_rect(other)))

    def test_plain_world_text_wraps_above_player_at_screen_edges(self):
        harbor = self.app.states.current
        harbor.camera = 0
        for x in (24, 240, 456):
            harbor.player.x = x
            surface = pygame.Surface((480, 270), pygame.SRCALPHA)
            rect = harbor.draw_player_text(surface, "Caught: Butterflyfish\nUncommon | 1.14 kg")
            head_top = harbor.player.screen_rect(0).top + harbor.player.sprite.get_bounding_rect().top
            self.assertTrue(pygame.Rect(4, 47, 472, 158).contains(rect))
            self.assertLessEqual(rect.bottom, head_top - 8)
            self.assertTrue(rect.contains(surface.get_bounding_rect()))
            self.assertEqual(surface.get_at(rect.topleft).a, 0)
            self.assertEqual(set(pygame.image.tobytes(surface, "RGBA")[3::4]), {0, 255})

    def test_player_and_inventory_captions_use_the_smaller_crisp_font(self):
        ui, harbor = self.app.ui, self.app.states.current
        self.assertLess(ui.caption.get_height(), ui.body.get_height())
        with patch.object(ui, 'outlined_label', wraps=ui.outlined_label) as labels:
            harbor.draw_player_text(self.app.canvas, 'Caught: Sardine')
            self.assertTrue(all(call.kwargs.get('font') is ui.prompt for call in labels.call_args_list))
        with patch.object(ui, 'outlined_label', wraps=ui.outlined_label) as labels:
            harbor.draw_hud(self.app.canvas)
        inventory = [call for call in labels.call_args_list if call.args[1] == harbor.INVENTORY_LABEL]
        self.assertEqual(len(inventory), 1)
        self.assertIs(inventory[0].kwargs['font'], ui.micro)

    def test_fishing_text_avoids_alert_and_meter_without_wide_panels(self):
        harbor = self.app.states.current
        harbor.player.x = self.app.progress.player_x = 645
        self.press(pygame.K_f)
        fishing = self.app.states.current
        original = harbor.draw_player_text
        blocks = []

        def record(*args, **kwargs):
            block = original(*args, **kwargs)
            blocks.append(block)
            return block

        with patch.object(harbor, "draw_player_text", side_effect=record), \
             patch("fih.screens.fishing.panel") as fishing_panel:
            self.app.render()
            for _ in range(1000):
                shake_input(self.app)
                self.app.states.update(1 / 60)
                if fishing.session.state == "bite": break
            self.assertEqual(fishing.session.state, "bite")
            self.app.render()
            player_rect = harbor.player.screen_rect(harbor.camera)
            alert = pygame.Rect(player_rect.centerx - 6, player_rect.y - 17, 12, 16)
            self.assertFalse(blocks[-1].colliderect(alert))
            self.press(pygame.K_SPACE)
            self.app.render()
            meter = fishing.panel.draw(self.app.canvas, fishing.session.reel,
                                       fishing.fish_image, player_rect, harbor.player.facing)
            self.assertFalse(blocks[-1].colliderect(meter))
            harbor.camera = 0
            for x in (24, 456):
                harbor.player.x = x
                for facing in (-1, 1):
                    harbor.player.facing = facing
                    self.app.render()
                    player_rect = harbor.player.screen_rect(0)
                    meter = fishing.panel.draw(self.app.canvas, fishing.session.reel,
                                               fishing.fish_image, player_rect, facing)
                    self.assertFalse(blocks[-1].colliderect(meter))
                    self.assertTrue(pygame.Rect(4, 47, 472, 158).contains(blocks[-1]))
            fishing_panel.assert_not_called()


if __name__ == "__main__": unittest.main()
