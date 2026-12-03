"""Bulk-sale confirmation, per-catch favorites and visible carried catches."""
import copy
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

os.environ['SDL_VIDEODRIVER']='dummy';os.environ['SDL_AUDIODRIVER']='dummy';os.environ['PYGAME_HIDE_SUPPORT_PROMPT']='1'
import pygame
from fih.fishing.rules import sale_value
from fih.app import GameApp
from fih.core.config import Config
from fih.gameplay.economy import Economy
from fih.world.player import Player
from fih.core.save import Progress
from fih.screens.economy import EconomyState
from fih.screens.fish_inventory import FishInventoryState
from fih.screens.harbor import HarborState
from fih.screens.sale_confirmation import SellAllConfirmState


class FavoriteSaleHoldingTests(unittest.TestCase):
    def setUp(self):
        self.directory=tempfile.TemporaryDirectory()
        self.app=GameApp(Config(audio_enabled=False,window_size=(480,270),save_path=Path(self.directory.name)/'progress.json'))
        self.p=self.app.progress=Progress(player_x=645,gold=100,discoveries={'sardine':3,'brep_ni_raffy':1},
            inventory_fish=[{'fish_id':'sardine','weight_kg':kg} for kg in (.2,.2,.4)]+[{'fish_id':'brep_ni_raffy','weight_kg':.3}])
        self.app.states.reset(HarborState(self.app));self.shore=self.app.states.current
        self.service=Economy(self.app.data,self.p,self.app.saves.save)
        self.assertTrue(self.app.saves.save(self.p))

    def tearDown(self):self.app.close();self.directory.cleanup()

    def press(self,key,**extra):
        self.app.handle_events([pygame.event.Event(pygame.KEYDOWN,key=key,**extra),pygame.event.Event(pygame.KEYUP,key=key)])

    def click(self,rect,button=1):
        self.app.handle_events([pygame.event.Event(pygame.MOUSEBUTTONDOWN,button=button,pos=rect.center)])

    def shop(self):
        shop=EconomyState(self.app,'sell');self.app.states.push(shop);return shop

    def test_favorite_is_per_individual_catch_and_survives_reload(self):
        self.service.toggle_favorite(0)
        loaded=self.app.saves.load()
        self.assertTrue(loaded.inventory_fish[0]['favorite'])
        self.assertFalse(loaded.inventory_fish[1].get('favorite',False))
        self.service.toggle_favorite(0)
        self.assertNotIn('favorite',self.app.saves.load().inventory_fish[0])
        saved=self.app.config.save_path.read_bytes()
        for invalid in (1,'yes',None):
            loaded.inventory_fish[0]['favorite']=invalid
            self.assertFalse(self.app.saves.save(loaded))
            self.assertEqual(self.app.config.save_path.read_bytes(),saved)

    def test_quote_and_sale_skip_favorites_with_exact_weight_based_payout(self):
        kept=self.p.inventory_fish[0];self.service.toggle_favorite(0)
        before=dict(self.p.discoveries)
        quote=self.service.sell_quote()
        expected=sum(sale_value(self.app.data.fish[c['fish_id']],c['weight_kg']) for c in self.p.inventory_fish[1:])
        self.assertEqual((quote.count,quote.protected_count,quote.gold),(3,1,expected))
        result=self.service.sell_all(quote)
        self.assertEqual(self.p.gold,100+expected)
        self.assertEqual(self.p.inventory_fish,[kept]);self.assertIs(self.p.inventory_fish[0],kept)
        self.assertEqual(self.app.saves.load().discoveries,before)
        self.assertIn(f'Sold for {expected:,} G',result)
        self.assertIn('1 favorite kept',result)

    def test_sell_all_requires_review_and_cancel_preserves_money_save_and_time(self):
        shop=self.shop();saved=self.app.config.save_path.read_bytes();before=copy.deepcopy(self.p.to_dict())
        self.press(pygame.K_s);dialog=self.app.states.current
        self.assertIsInstance(dialog,SellAllConfirmState);self.assertEqual(dialog.menu.selected,0)
        self.app.states.update(60);self.app.render()
        self.assertEqual(self.p.to_dict(),before)
        self.press(pygame.K_RETURN,repeat=True)
        self.assertIs(self.app.states.current,dialog)
        self.press(pygame.K_ESCAPE)
        self.assertIs(self.app.states.current,shop)
        self.assertEqual(self.p.to_dict(),before);self.assertEqual(self.app.config.save_path.read_bytes(),saved)

    def test_confirmation_displays_quote_and_cannot_double_sell_from_queued_enter(self):
        self.service.toggle_favorite(0);shop=self.shop()
        self.click(shop.action_buttons()[1][0]);dialog=self.app.states.current;quote=dialog.quote
        with patch.object(self.app.ui,'label',wraps=self.app.ui.label) as labels:self.app.render()
        self.assertIn(f'You earn {quote.gold:,} G',[call.args[1] for call in labels.call_args_list])
        self.assertIn('3 to sell | 1 favorite kept',[call.args[1] for call in labels.call_args_list])
        self.press(pygame.K_RIGHT)
        self.app.handle_events([pygame.event.Event(pygame.KEYDOWN,key=pygame.K_RETURN),pygame.event.Event(pygame.KEYDOWN,key=pygame.K_RETURN)])
        self.assertEqual(self.p.gold,100+quote.gold);self.assertEqual(len(self.p.inventory_fish),1)
        dialog.confirm();self.assertEqual(self.p.gold,100+quote.gold)
        self.assertIn(f'Sold for {quote.gold:,} G',shop.notice)

    def test_all_favorites_disable_bulk_sale_and_stale_quotes_do_not_sell(self):
        for i in range(len(self.p.inventory_fish)):self.service.toggle_favorite(i)
        shop=self.shop();before=copy.deepcopy(self.p.to_dict())
        self.assertFalse(shop.action_buttons()[1][-1])
        self.press(pygame.K_s);self.assertIs(self.app.states.current,shop)
        self.assertIn('All catches are favorites',shop.notice);self.assertEqual(self.p.to_dict(),before)
        self.service.toggle_favorite(1);shop.rebuild();self.press(pygame.K_s)
        self.p.inventory_fish[1]['weight_kg']=.5
        self.click(self.app.states.current.menu.rects[1])
        self.assertEqual(self.p.gold,100);self.assertEqual(len(self.p.inventory_fish),4)
        self.assertIn('Inventory changed',shop.notice)

    def test_failed_sale_and_favorite_restore_objects_and_held_catch(self):
        catch=self.p.inventory_fish[1];self.shore.hold_catch(catch)
        shop=self.shop();before=copy.deepcopy(self.p.to_dict());saved=self.app.config.save_path.read_bytes()
        self.press(pygame.K_s);dialog=self.app.states.current
        with patch.object(shop.service,'save',return_value=False):self.click(dialog.menu.rects[1])
        self.assertEqual(self.p.to_dict(),before);self.assertEqual(self.app.config.save_path.read_bytes(),saved)
        self.assertIs(self.p.inventory_fish[1],catch);self.assertIs(self.shore.held_catch,catch)
        self.assertEqual(self.shore.player.held_fish_id,'sardine')
        self.app.states.pop();self.press(pygame.K_BACKQUOTE);inventory=self.app.states.current
        with patch.object(inventory.service,'save',return_value=False):self.press(pygame.K_f)
        self.assertFalse(catch.get('favorite',False));self.assertIs(self.shore.held_catch,catch)
        self.assertIn('Could not save favorite',inventory.notice)

    def test_keyboard_mouse_stars_and_hold_controls_use_the_selected_catch(self):
        self.press(pygame.K_BACKQUOTE);inventory=self.app.states.current
        self.press(pygame.K_f);self.assertTrue(self.p.inventory_fish[0]['favorite'])
        self.press(pygame.K_f,repeat=True);self.assertTrue(self.p.inventory_fish[0]['favorite'])
        self.click(inventory.FAVORITE_RECT);self.assertFalse(self.p.inventory_fish[0].get('favorite',False))
        self.click(inventory.fish_slot_rect(1),button=3)
        self.assertTrue(self.p.inventory_fish[1]['favorite']);self.assertEqual(inventory.selected,1)
        catch=self.p.inventory_fish[1];self.click(inventory.HOLD_RECT)
        self.assertIs(self.app.states.current,self.shore);self.assertIs(self.shore.held_catch,catch)
        self.assertEqual(self.shore.player.held_fish_id,'sardine');self.assertIsNone(self.shore.player.held_rod_id)
        self.press(pygame.K_f);self.assertIs(self.app.states.current,self.shore)
        self.press(pygame.K_1);self.assertTrue(self.shore.using_rod);self.assertIsNone(self.shore.player.held_fish_id)
        self.press(pygame.K_4);self.assertIs(self.shore.held_catch,self.p.inventory_fish[0])
        self.press(pygame.K_4);self.assertIsNone(self.shore.held_catch)

    def test_old_catch_can_be_held_without_being_in_recent_hotbar(self):
        self.p.inventory_fish=[{'fish_id':'sardine','weight_kg':.2+i/100} for i in range(8)]
        self.shore.refresh_hotbar();first=self.p.inventory_fish[0]
        self.press(pygame.K_BACKQUOTE);self.press(pygame.K_RETURN)
        self.assertIs(self.shore.held_catch,first);self.assertEqual(self.shore.selected_slot,-1)
        self.assertFalse(self.shore.using_rod);self.assertEqual(self.shore.player.held_fish_id,'sardine')
        self.service.sell(1);self.shore.refresh_hotbar();self.assertIs(self.shore.held_catch,first)

    def test_bulk_sale_remaps_held_favorite_and_explicit_single_sale_clears_it(self):
        kept=self.p.inventory_fish[2];self.service.toggle_favorite(2);self.shore.hold_catch(kept)
        shop=self.shop();self.press(pygame.K_s);self.click(self.app.states.current.menu.rects[1])
        self.assertEqual(self.p.inventory_fish,[kept]);self.assertIs(self.shore.held_catch,kept)
        self.assertEqual(self.shore.selected_slot,3)
        shop.activate()  # Explicitly selling one selected catch remains available.
        self.assertFalse(self.p.inventory_fish);self.assertIsNone(self.shore.held_catch)
        self.assertIsNone(self.shore.player.held_fish_id)

    def test_carried_fish_are_mirrored_bob_with_walking_and_render_from_cache(self):
        for character in ('boy','girl'):
            player=Player(self.app.assets,character,50,64)
            player.set_held_fish(self.app.data.fish['cennejay_ray'])
            for facing in (-1,1):
                player.facing=facing
                for direction in (0,facing):
                    player.direction=direction;player.walk_time=.2
                    with patch('pygame.image.load',side_effect=AssertionError('Image loaded during draw')):
                        surface=pygame.Surface((110,100),pygame.SRCALPHA);player.draw(surface,0)
                    bounds=surface.get_bounding_rect();body=player.screen_rect()
                    self.assertTrue(bounds.left<body.left if facing<0 else bounds.right>body.right)
                    self.assertEqual(set(pygame.image.tobytes(surface,'RGBA')[3::4]),{0,255})


if __name__=='__main__':unittest.main()
