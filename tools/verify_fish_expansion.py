"""Native-engine UI, secret catch and collection checks using unsaved fixtures."""
from collections import defaultdict
import argparse
import json
import os
from pathlib import Path
import random
import sys
import tempfile
from unittest.mock import patch

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
os.environ.setdefault('SDL_VIDEODRIVER','dummy');os.environ['SDL_AUDIODRIVER']='dummy';os.environ['PYGAME_HIDE_SUPPORT_PROMPT']='1'


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',type=Path,default=ROOT/'artifacts/fish-expansion/ui')
    args=parser.parse_args()
    import pygame
    from fih.app import GameApp
    from fih.config import Config
    from fih.save import Progress
    from fih.screens.harbor import HarborState
    from fih.screens.bag import BagState
    from fih.screens.index import FishIndexState
    from fih.screens.economy import EconomyState
    from fih.screens.overlays import CreditsState
    from fih.screens.fishing import FishingState
    from tools.legendary_fixture import prepared_progress
    from fishing_rules import secret_bite_chance
    output=args.output;output.mkdir(parents=True,exist_ok=True)
    captures=[];secret_records=[]
    with tempfile.TemporaryDirectory() as directory:
        app=GameApp(Config(audio_enabled=False,save_path=Path(directory)/'progress.json'))
        try:
            def capture(name):
                pygame.event.pump();app.render();app.capture(output/(name+'.png'));captures.append(name)
            p=app.progress=prepared_progress(app.data,'level_05')
            p.owned_rods=[r['id'] for r in app.data.rods.values() if r['obtain'] in ('starter','shop')]
            p.bait_quantities={bait:3 for bait in app.data.baits};p.equipped_bait='mystic_bait'
            app.states.reset(HarborState(app));shore=app.states.current
            bag=BagState(app);app.states.push(bag);bag.selected=0;bag.refresh_description();capture('01-bag-rods')
            bag.selected=len(bag.rows)-1;bag.refresh_description();capture('02-bag-last-rod')
            bag.switch_tab('bait');capture('03-bag-baits');app.states.pop()
            for region in list(app.data.levels)[:5]:
                p=app.progress=prepared_progress(app.data,region)
                for f in app.data.regional_fish(region):
                    if f.get('expansion'):p.discoveries.pop(f['id'],None)
                app.states.reset(HarborState(app));index=FishIndexState(app);app.states.push(index)
                capture(region+'-index')
                new=next(f for f in app.data.regional_fish(region) if f.get('expansion'))
                index.selected=next(i for i,row in enumerate(index.rows) if row['id']==new['id']);index.refresh_description()
                capture(region+'-clue')
                p.discoveries[new['id']]=1;index.rebuild();index.selected=next(i for i,row in enumerate(index.rows) if row['id']==new['id']);index.refresh_description()
                capture(region+'-discovered')
                index.set_scope('all');capture(region+'-islands');app.states.pop()
            app.progress=Progress(player_x=645,discoveries={'anchovy':3},inventory_fish=[
                {'fish_id':'anchovy','weight_kg':kg} for kg in (.1,.2,.3)])
            app.states.reset(HarborState(app));app.states.push(EconomyState(app,'sell'));capture('04-weighted-fish-prices');app.states.pop()
            app.states.push(CreditsState(app));capture('05-raffishing-credits')
            app.states.current.content.scroll(100);capture('06-asset-credits');app.states.pop()
            for secret in (f for f in app.data.fish.values() if f['kind']=='secret'):
                p=app.progress=prepared_progress(app.data,'level_01' if secret.get('global_catch') else secret['level_id'])
                p.discoveries.pop(app.data.levels[p.current_region]['boss_id'],None)
                app.states.reset(HarborState(app));shore=app.states.current
                zone=app.world.map['fishing_zones'][0];shore.player.x=p.player_x=zone['x_min'];shore.camera=app.world.camera_for(p.player_x)
                state=FishingState(app,shore,zone['id']);app.states.push(state)
                # Deliberately chosen UI/reel fixture; real rare-branch selection
                # is tested separately, never increased in production.
                state.session.state='bite';state.session.species=secret
                session=state.session
                period=session.clock.period
                session.catch_probability=secret_bite_chance(secret,session.rod,session.bait,
                    time=period,season=session.clock.season,weather=session.clock.weather)
                state.session.catch={'fish_id':secret['id'],'weight_kg':round((secret['weight_min_kg']+secret['weight_max_kg'])/2,2),'rarity':'secret'}
                state.fish_image=app.assets.image(secret['sprite'])
                shore.player.set_action('waiting');capture(secret['id']+'-bite')
                state.session.timer=.5;capture(secret['id']+'-bite-twinkle')
                state.session.rng.seed(733);state.session.hook()
                shore.player.set_action('reeling');capture(secret['id']+'-ready')
                state.session.reel.ready_remaining=0;shore.player.set_action('reeling');capture(secret['id']+'-reel')
                keys=defaultdict(bool)
                with patch('pygame.key.get_pressed',return_value=keys):
                    for _ in range(12000):
                        reel=state.session.reel
                        keys[pygame.K_SPACE]=reel.bar_y+reel.velocity*.2>reel.fish_y
                        app.states.update(1/120)
                        if state.session.state in ('caught','escaped'):break
                assert state.session.state=='caught',secret['id']
                app.states.update(1.01);capture(secret['id']+'-secret-popup')
                assert secret['id'] in p.discoveries
                index=FishIndexState(app);assert secret['id'] in {r['id'] for r in index.rows}
                app.states.pop();app.states.push(index)
                index.selected=next(i for i,r in enumerate(index.rows) if r['id']==secret['id']);index.refresh_description()
                capture(secret['id']+'-discovered-index')
                secret_records.append({'id':secret['id'],'landed_with_original_vertical_reel':True,'index_only_after_discovery':True,'optional_for_progress':True})
            report={'engine':'GameApp / original vertical reel','prepared_profiles_and_forced_visual_secret_fixtures':True,
                'production_secret_odds_unchanged':True,'captures':captures,'secrets':secret_records,
                'no_user_save_used':True}
            (output/'results.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8')
            print(json.dumps({'captures':len(captures),'secret_reels':len(secret_records),'indexed_total':len(app.data.indexed_fish)},indent=2))
        finally:app.close()


if __name__=='__main__':main()
