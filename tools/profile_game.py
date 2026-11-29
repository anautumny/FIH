"""Repeatable update/render benchmarks and profiles using isolated game fixtures."""
import argparse
from collections import defaultdict
import cProfile
import hashlib
import io
import json
import os
from pathlib import Path
import pstats
import random
import sys
import tempfile
import time
from unittest.mock import patch

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
os.environ.setdefault('SDL_VIDEODRIVER','dummy')
os.environ['SDL_AUDIODRIVER']='dummy'
os.environ['PYGAME_HIDE_SUPPORT_PROMPT']='1'


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',type=Path,default=ROOT/'artifacts/optimization/baseline')
    parser.add_argument('--frames',type=int,default=180)
    args=parser.parse_args()
    if args.frames<30:parser.error('--frames must be at least 30')
    args.output.mkdir(parents=True,exist_ok=True)
    import pygame
    from fih.app import GameApp
    from fih.config import Config
    from fih.screens.harbor import HarborState
    from fih.screens.abyss import AbyssState
    from fih.screens.fishing import FishingState
    from fih.screens.boss import BossState
    from fih.screens.index import FishIndexState
    from tools.legendary_fixture import prepared_progress
    from vertical_reeling import Reeling
    from fih.shake import ShakeSequence

    cases=(('menu','level_01','clear',720,None,(1440,810)),
           ('harbor','level_01','clear',720,None,(1440,810)),
           ('port-storm','level_02','storm',960,None,(1440,810)),
           ('highlands-thunder','level_04','thunder',1260,None,(1440,810)),
           ('harbor-1080p','level_01','clear',720,None,(1920,1080)),
           ('index','level_05','fog',480,'index',(1440,810)),
           ('shake','level_04','drizzle',780,'shake',(1440,810)),
           ('reel','level_04','thunder',1260,'reel',(1440,810)),
           ('catfish','level_01','fog',1260,'boss',(1440,810)),
           ('serpent-phase-two','final_boss','clear',1260,'boss',(1440,810)))
    report={'driver':None,'budget_ms':1000/60,'frames_per_case':args.frames,
            'warmup_frames':30,'profile_frames':60,'isolated_unsaved_fixtures':True,'cases':[]}
    with tempfile.TemporaryDirectory() as directory:
        app=GameApp(Config(audio_enabled=False,save_path=Path(directory)/'progress.json'))
        keys=defaultdict(bool)
        try:
            report['driver']=pygame.display.get_driver()
            with patch('pygame.mouse.get_pos',return_value=(-100,-100)), \
                 patch('pygame.key.get_pressed',return_value=keys), \
                 patch('fih.menu_background.datetime') as local_clock:
                local_clock.now.return_value.hour=14
                for name,region,weather,minutes,mode,window_size in cases:
                    if app.window.get_size()!=window_size:
                        app.handle_events([pygame.event.Event(pygame.VIDEORESIZE,w=window_size[0],h=window_size[1])])
                    if name!='menu':
                        p=app.progress=prepared_progress(app.data,region)
                        p.day,p.time_minutes=16,minutes
                        app.states.reset(AbyssState(app) if region=='final_boss' else HarborState(app))
                        shore=app.states.current;shore.notice_time=0
                        for seed in range(2000):
                            p.weather_seed=seed
                            if shore.time.weather==weather:break
                        assert shore.time.weather==weather
                        zone=app.world.map['fishing_zones'][0]
                        shore.player.x=p.player_x=zone['x_min']
                        shore.camera=app.world.camera_for(p.player_x)
                        if mode=='index':app.states.push(FishIndexState(app))
                        elif mode in ('shake','reel'):
                            state=FishingState(app,shore,zone['id']);app.states.push(state)
                            if mode=='shake':
                                state.session.state='shaking'
                                state.session.shake=ShakeSequence(state.session.shake.required,rng=random.Random(733))
                                state.harbor.player.set_action('waiting')
                            else:
                                fish=app.data.fish['sapphire_trout']
                                state.session.state,state.session.species='reeling',fish
                                state.session.reel=Reeling(state.session.rod,fish,rng=random.Random(733))
                                state.session.reel.ready_remaining=0
                                state.fish_image=app.assets.image(fish['sprite'])
                                shore.player.set_action('reeling')
                        elif mode=='boss':
                            boss=app.data.levels[region]['boss_id']
                            state=BossState(app,shore,boss);app.states.push(state)
                            encounter=state.encounter
                            encounter.rng.seed(733);encounter._plan_key=encounter._plan=None
                            encounter._phase_one_history.clear();encounter.invulnerable=1000
                            if region=='final_boss':encounter.resistance=40
                            encounter.attack_plan
                    serial=0
                    def frame():
                        nonlocal serial
                        if mode=='reel':
                            state.session.reel.progress=20+serial%70
                        app.states.update(1/120);app.audio.update();app.render();serial+=1
                    for _ in range(30):frame()
                    samples=[]
                    for _ in range(args.frames):
                        pygame.event.pump()
                        start=time.perf_counter();frame();samples.append((time.perf_counter()-start)*1000)
                    canvas=pygame.image.tobytes(app.canvas,'RGB')
                    window=pygame.image.tobytes(app.window,'RGB')
                    app.capture(args.output/(name+'.png'))
                    profiler=cProfile.Profile();profiler.enable()
                    for _ in range(60):frame()
                    profiler.disable()
                    stream=io.StringIO();stats=pstats.Stats(profiler,stream=stream).sort_stats('cumulative')
                    stats.print_stats(35)
                    (args.output/(name+'-profile.txt')).write_text(stream.getvalue(),encoding='utf-8')
                    font_calls=sum(counts[1] for key,counts in stats.stats.items() if "method 'render' of 'pygame.font.Font'" in key[2])
                    scale_calls=sum(counts[1] for key,counts in stats.stats.items() if 'pygame.transform.scale' in key[2])
                    record={'name':name,'window_size':window_size,'mean_ms':round(sum(samples)/len(samples),4),
                        'p95_ms':round(sorted(samples)[int(len(samples)*.95)],4),'max_ms':round(max(samples),4),
                        'canvas_sha256':hashlib.sha256(canvas).hexdigest(),
                        'window_sha256':hashlib.sha256(window).hexdigest(),
                        'profile_font_renders':font_calls,'profile_scale_calls':scale_calls}
                    report['cases'].append(record)
                    print(json.dumps(record),flush=True)
            assert not app.config.save_path.exists()
            (args.output/'results.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8')
        finally:app.close()


if __name__=='__main__':main()
