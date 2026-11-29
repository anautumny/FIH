"""Native shop review with isolated prepared profiles; not earned progression."""
import argparse
import copy
import json
import os
from pathlib import Path
import sys
import tempfile

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--visible',action='store_true')
    parser.add_argument('--output',type=Path,default=ROOT/'artifacts/economy-balance/shop')
    args=parser.parse_args()
    os.environ['PYGAME_HIDE_SUPPORT_PROMPT']='1'
    os.environ['SDL_AUDIODRIVER']='dummy'
    if not args.visible:os.environ['SDL_VIDEODRIVER']='dummy'
    import pygame
    from fih.app import GameApp
    from fih.config import Config
    from fih.screens.harbor import HarborState
    from fih.screens.economy import EconomyState
    from tools.legendary_fixture import prepared_progress
    args.output.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory() as directory:
        app=GameApp(Config(audio_enabled=False,save_path=Path(directory)/'progress.json'))
        records=[]
        try:
            def press():app.handle_events([pygame.event.Event(pygame.KEYDOWN,key=pygame.K_RETURN)])
            def capture(name):
                pygame.event.pump();app.render();app.capture(args.output/(name+'.png'))
            for region in list(app.data.levels)[:5]:
                p=app.progress=prepared_progress(app.data,region)
                p.owned_rods=[r for r in p.owned_rods if app.data.rods[r]['level_id']!=region or app.data.rods[r]['obtain']=='starter']
                p.equipped_rod=p.owned_rods[-1]
                rods=sorted((r for r in app.data.rods.values() if r['level_id']==region and r['obtain']=='shop'),key=lambda r:r['tier'])
                p.gold=sum(r['price_gold'] for r in rods)+50
                app.states.reset(HarborState(app));screen=EconomyState(app,'rods');app.states.push(screen)
                screen.selected=len(screen.rows)-1;screen.refresh_description()
                before=copy.deepcopy(p.to_dict());press()
                assert p.to_dict()==before and 'first' in screen.notice
                assert not screen.action_items()[0][2]
                capture(region+'-latest-locked')
                for index,rod in enumerate(rods):
                    screen.selected=next(i for i,r in enumerate(screen.rows) if r['id']==rod['id']);screen.refresh_description()
                    assert screen.action_items()[0][2]
                    press();assert app.saves.load().equipped_rod==rod['id']
                    capture(region+'-purchase-'+str(index+1))
                    if index<len(rods)-1:
                        screen.selected+=1;screen.refresh_description()
                        assert not screen.rows[screen.selected]['locked']
                        capture(region+'-next-unlocked-'+str(index+1))
                assert p.gold==50
                records.append({'region':region,'order':[r['id'] for r in rods],
                                'prices':[r['price_gold'] for r in rods],'all_saved_once':True})
            report={'driver':pygame.display.get_driver(),'prepared_temporary_profiles':True,'regions':records}
            (args.output/'results.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
            print(json.dumps(report,indent=2))
        finally:app.close()


if __name__=='__main__':main()
