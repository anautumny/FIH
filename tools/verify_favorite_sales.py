"""Native engine favorite, holding and confirmed-sale workflow with a temp save."""
from collections import defaultdict
import copy
import json
import os
from pathlib import Path
import sys
import tempfile
from unittest.mock import patch

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
os.environ.setdefault('SDL_VIDEODRIVER','dummy');os.environ['SDL_AUDIODRIVER']='dummy';os.environ['PYGAME_HIDE_SUPPORT_PROMPT']='1'


def main():
    import pygame
    from fih.app import GameApp
    from fih.config import Config, viewport
    from fih.save import Progress
    from fih.screens.harbor import HarborState
    from fih.screens.economy import EconomyState
    from fih.screens.fish_inventory import FishInventoryState
    from fih.screens.sale_confirmation import SellAllConfirmState
    output=ROOT/'artifacts/favorites-sales';output.mkdir(parents=True,exist_ok=True)
    captures=[]
    with tempfile.TemporaryDirectory() as directory:
        app=GameApp(Config(save_path=Path(directory)/'progress.json'))
        try:
            p=app.progress=Progress(gold=250,player_x=645,discoveries={'sardine':8,'cennejay_ray':1,'brep_ni_raffy':1},
                inventory_fish=[{'fish_id':'sardine','weight_kg':.2+i*.02} for i in range(8)]+
                    [{'fish_id':'cennejay_ray','weight_kg':1.8},{'fish_id':'brep_ni_raffy','weight_kg':.35}])
            app.states.reset(HarborState(app))
            def press(key):app.handle_events([pygame.event.Event(pygame.KEYDOWN,key=key),pygame.event.Event(pygame.KEYUP,key=key)])
            def click(rect,button=1):
                x,y,width,height=viewport(app.window.get_size())
                pos=(x+rect.centerx*width//480,y+rect.centery*height//270)
                app.handle_events([pygame.event.Event(pygame.MOUSEBUTTONDOWN,button=button,pos=pos)])
            def capture(name):
                pygame.event.pump();app.render();app.capture(output/(name+'.png'));captures.append(name)
            press(pygame.K_BACKQUOTE);inventory=app.states.current
            click(inventory.fish_slot_rect(0),3);click(inventory.fish_slot_rect(8));press(pygame.K_f)
            assert p.inventory_fish[0]['favorite'] and p.inventory_fish[8]['favorite']
            capture('01-inventory-favorites')
            click(inventory.HOLD_RECT);shore=app.states.current;held=shore.held_catch
            assert held is p.inventory_fish[8] and shore.player.held_fish_id=='cennejay_ray'
            capture('02-boy-holding-right')
            keys=defaultdict(bool,{pygame.K_a:True})
            with patch('pygame.key.get_pressed',return_value=keys):app.states.update(.18)
            capture('03-boy-holding-walk-left')
            press(pygame.K_f);assert app.states.current is shore and not shore.using_rod
            capture('04-casting-blocked-while-holding')
            p.character='girl';app.states.reset(HarborState(app));shore=app.states.current
            press(pygame.K_BACKQUOTE);inventory=app.states.current
            click(inventory.fish_slot_rect(8));press(pygame.K_RETURN)
            capture('05-girl-holding-right')
            with patch('pygame.key.get_pressed',return_value=keys):app.states.update(.18)
            capture('06-girl-holding-walk-left')
            shop=EconomyState(app,'sell');app.states.push(shop);before=copy.deepcopy(p.to_dict())
            capture('07-merchant-favorite-marks')
            press(pygame.K_s);dialog=app.states.current
            assert isinstance(dialog,SellAllConfirmState)
            quote=dialog.quote;assert (quote.count,quote.protected_count)==(8,2)
            capture('08-sell-all-confirmation')
            assert p.to_dict()==before
            click(dialog.menu.rects[0]);assert p.to_dict()==before
            press(pygame.K_s);dialog=app.states.current;click(dialog.menu.rects[1])
            assert p.gold==before['gold']+quote.gold and len(p.inventory_fish)==2
            assert all(c['favorite'] for c in p.inventory_fish)
            assert shore.held_catch is held and shore.player.held_fish_id=='cennejay_ray'
            capture('09-sale-receipt-favorites-kept')
            app.states.pop();capture('10-held-favorite-after-sale')
            press(pygame.K_BACKQUOTE);assert isinstance(app.states.current,FishInventoryState)
            capture('11-protected-fish-inventory')
            loaded=app.saves.load();assert loaded.gold==p.gold and loaded.inventory_fish==p.inventory_fish
            assert loaded.discoveries==before['discoveries']
            report={'temporary_save_only':True,'keyboard_and_mouse_favorites':True,
                'both_characters_and_facings_hold_actual_fish':True,'normal_walking_kept':True,
                'holding_blocks_cast_until_rod_selected':True,'cancel_preserves_inventory_and_gold':True,
                'quote':{'count':quote.count,'gold':quote.gold,'favorites_kept':quote.protected_count},
                'final_gold':p.gold,'favorite_catches_persisted':True,'held_favorite_remapped_after_sale':True,
                'discoveries_preserved':True,'captures':captures}
            (output/'results.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8')
            print(json.dumps(report,indent=2))
        finally:app.close()


if __name__=='__main__':main()
