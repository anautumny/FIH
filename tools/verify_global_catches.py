"""Actual-engine optional catches on all islands using explicit rare-roll fixtures."""
from collections import defaultdict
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
    import pygame
    from fih.app import GameApp
    from fih.config import Config
    from fih.screens.harbor import HarborState
    from fih.screens.abyss import AbyssState
    from fih.screens.fishing import FishingState
    from fih.screens.index import FishIndexState
    from tools.legendary_fixture import prepared_progress
    from tools.global_catch_fixture import prepare_optional_roll
    output=ROOT/'artifacts/global-catches/engine';output.mkdir(parents=True,exist_ok=True)
    cases=[];captures=[]
    with tempfile.TemporaryDirectory() as directory:
        app=GameApp(Config(save_path=Path(directory)/'progress.json'))
        try:
            def capture(name):
                pygame.event.pump();app.render();app.capture(output/(name+'.png'));captures.append(name)
            for region in app.data.levels:
                for id in ('cennejay_ray','brep_ni_raffy'):
                    p=app.progress=prepared_progress(app.data,region);p.duplicate_streak=7
                    completed=list(p.completed_regions)
                    app.states.reset((AbyssState if region=='final_boss' else HarborState)(app))
                    shore=app.states.current;zone=app.world.map['fishing_zones'][0]
                    shore.player.x=p.player_x=(zone['x_min']+zone['x_max'])/2;shore.camera=app.world.camera_for(p.player_x)
                    index=FishIndexState(app)
                    assert id not in {row['id'] for row in index.rows}
                    state=FishingState(app,shore,zone['id']);app.states.push(state)
                    prepare_optional_roll(state.session,id,shore.time.period)
                    app.states.update(1/120)
                    assert state.session.state=='bite' and state.session.species['id']==id,(region,id,state.session.state,state.session.catch)
                    prefix=region+'-'+id;capture(prefix+'-bite')
                    # Only the bite was deliberately selected. The reel uses
                    # its unmodified physics with normal seeded random turns.
                    state.session.rng=random.Random(733)
                    app.handle_events([pygame.event.Event(pygame.KEYDOWN,key=pygame.K_SPACE),pygame.event.Event(pygame.KEYUP,key=pygame.K_SPACE)])
                    assert state.session.state=='reeling';capture(prefix+'-ready')
                    keys=defaultdict(bool)
                    with patch('pygame.key.get_pressed',return_value=keys):
                        for frame in range(12000):
                            reel=state.session.reel;keys[pygame.K_SPACE]=reel.bar_y+reel.velocity*.2>reel.fish_y
                            app.states.update(1/120)
                            if frame==240:capture(prefix+'-reel')
                            if state.session.state in ('caught','escaped'):break
                    assert state.session.state=='caught',(region,id)
                    app.states.update(1.02);capture(prefix+'-caught')
                    assert len(p.inventory_fish)==1 and p.discoveries[id]==1
                    assert p.completed_regions==completed and p.duplicate_streak==7
                    assert app.saves.load().discoveries[id]==1
                    app.states.pop();index=FishIndexState(app);app.states.push(index)
                    index.selected=next(i for i,row in enumerate(index.rows) if row['id']==id);index.refresh_description()
                    capture(prefix+'-index')
                    assert 'Optional' in index.rows[index.selected]['status']
                    assert id not in {f['id'] for f in app.data.indexed_fish}
                    cases.append({'region':region,'id':id,'probability':state.session.catch_probability,
                        'landed_original_vertical_reel':True,'saved_optional_index':True,
                        'completion_and_pity_unchanged':True})
            report={'explicit_rare_roll_fixtures':True,'production_odds_unchanged':True,
                'required_collection':len(app.data.indexed_fish),'cases':cases,'captures':captures,'user_save_used':False}
            (output/'results.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8')
            print(json.dumps({'actual_reels_landed':len(cases),'regions':len(app.data.levels),'captures':len(captures),'required_collection':len(app.data.indexed_fish)},indent=2))
        finally:app.close()


if __name__=='__main__':main()
