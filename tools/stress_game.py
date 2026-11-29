"""Deterministic mixed-input stress tests using explicitly prepared temp saves."""
import argparse
from collections import Counter,defaultdict,deque
import json
import os
from pathlib import Path
import random
import sys
import tempfile
import weakref
from unittest.mock import patch

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
os.environ.setdefault('SDL_VIDEODRIVER','dummy')
os.environ['SDL_AUDIODRIVER']='dummy'
os.environ['PYGAME_HIDE_SUPPORT_PROMPT']='1'


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--seed',type=int,default=20261129)
    parser.add_argument('--steps',type=int,default=1500,help='Input batches per region')
    parser.add_argument('--output',type=Path,default=ROOT/'artifacts/game-audit/stress')
    args=parser.parse_args();args.output.mkdir(parents=True,exist_ok=True)
    import pygame
    from fih.app import GameApp
    from fih.config import Config,viewport
    from fih.screens.main_menu import MainMenuState
    from fih.screens.harbor import HarborState
    from fih.screens.abyss import AbyssState
    from fih.screens.fishing import FishingState
    from fih.screens.boss import BossState
    from fih.shake import ShakeSequence
    from tools.legendary_fixture import prepared_progress
    rng=random.Random(args.seed);keys=defaultdict(bool)
    choices=(pygame.K_RETURN,pygame.K_ESCAPE,pygame.K_F1,pygame.K_SPACE,pygame.K_TAB,
        pygame.K_1,pygame.K_2,pygame.K_3,pygame.K_4,pygame.K_BACKQUOTE,
        pygame.K_i,pygame.K_b,pygame.K_m,pygame.K_h,pygame.K_t,pygame.K_n,
        pygame.K_f,pygame.K_q,pygame.K_w,pygame.K_e,pygame.K_r,pygame.K_a,
        pygame.K_s,pygame.K_d,pygame.K_x,pygame.K_u,pygame.K_UP,pygame.K_DOWN,
        pygame.K_LEFT,pygame.K_RIGHT,pygame.K_PAGEUP,pygame.K_PAGEDOWN,pygame.K_HOME,pygame.K_END)
    states=Counter();inputs=Counter();trace=deque(maxlen=24);seen=weakref.WeakSet();episodes=[];restarts=0
    with tempfile.TemporaryDirectory() as directory:
        app=GameApp(Config(audio_enabled=False,window_size=(480,270),save_path=Path(directory)/'progress.json'))
        try:
            with patch('pygame.key.get_pressed',return_value=keys),patch('pygame.mouse.get_pos',return_value=(240,135)):
                for region in app.data.levels:
                    app.states.reset(MainMenuState(app))
                    p=prepared_progress(app.data,region)
                    p.gold,p.weather_seed=250000,733
                    p.player_x=app.get_world(region).map['fishing_zones'][0]['x_min']
                    app.progress=p
                    app.states.reset(AbyssState(app) if region=='final_boss' else HarborState(app))
                    assert app.saves.save(p)
                    keys.clear()
                    for step in range(args.steps):
                        state=app.states.current
                        if state not in seen:
                            seen.add(state)
                            if isinstance(state,FishingState):
                                state.session.rng.seed(args.seed+step)
                                state.session.shake=ShakeSequence(state.session.shake.required,random.Random(args.seed+step))
                            elif isinstance(state,BossState):
                                state.encounter.rng.seed(args.seed+step)
                                state.encounter._plan=state.encounter._plan_key=None
                                state.encounter._phase_one_history.clear()
                        states[type(state).__name__]+=1
                        kind=rng.randrange(100)
                        if kind<68:
                            key=rng.choice(choices)
                            if kind<14:
                                keys[key]=False;event=pygame.event.Event(pygame.KEYUP,key=key)
                            else:
                                repeat=bool(keys[key] and rng.random()<.5);keys[key]=True
                                event=pygame.event.Event(pygame.KEYDOWN,key=key,repeat=repeat)
                        elif kind<88:
                            x,y,width,height=viewport(app.window.get_size())
                            event=pygame.event.Event(pygame.MOUSEBUTTONDOWN,button=1,
                                pos=(x+rng.randrange(480)*width//480,y+rng.randrange(270)*height//270))
                        elif kind<94:event=pygame.event.Event(pygame.MOUSEWHEEL,x=0,y=rng.choice((-2,-1,1,2)))
                        elif kind<98:
                            width,height=rng.choice(((480,270),(1000,600),(1440,810)))
                            event=pygame.event.Event(pygame.VIDEORESIZE,w=width,h=height)
                        else:event=pygame.event.Event(pygame.WINDOWFOCUSLOST)
                        inputs[pygame.event.event_name(event.type)]+=1
                        trace.append({'region':region,'step':step,'state':type(state).__name__,
                                      'event':pygame.event.event_name(event.type),'fields':event.dict})
                        app.handle_events([event])
                        if not app.running:
                            restarts+=1;app.running=True;keys.clear()
                            app.states.reset(MainMenuState(app))
                        app.states.update(1/60)
                        if step%4==0:pygame.event.pump();app.render()
                        assert app.states.current is not None,'Empty active state stack'
                        if app.progress is not None:
                            app.progress.validate(app.data)
                            assert len(app.progress.inventory_fish)<=30
                    app.render();app.capture(args.output/(region+'-end.png'))
                    if app.config.save_path.exists():
                        assert app.saves.load() is not None,app.saves.error
                    episodes.append({'region_fixture':region,'input_batches':args.steps})
            report={'seed':args.seed,'driver':pygame.display.get_driver(),
                'prepared_funded_fixtures_not_earned_playthrough':True,'temporary_saves_only':True,
                'total_input_batches':sum(e['input_batches'] for e in episodes),
                'quit_and_menu_restarts':restarts,'states':dict(states),'inputs':dict(inputs),'episodes':episodes}
            (args.output/'results.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8')
            print(json.dumps(report,indent=2))
        except Exception:
            (args.output/'failure-trace.json').write_text(json.dumps(list(trace),indent=2)+'\n',encoding='utf-8')
            raise
        finally:app.close()


if __name__=='__main__':main()
