"""Native scene, occlusion, reflection and real-hour menu inspection fixtures."""
import argparse
import json
import os
from pathlib import Path
import sys
import tempfile
from unittest.mock import patch

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--visible',action='store_true')
    parser.add_argument('--output',type=Path,default=ROOT/'artifacts/placement-fixes/native')
    args=parser.parse_args()
    os.environ['PYGAME_HIDE_SUPPORT_PROMPT']='1';os.environ['SDL_AUDIODRIVER']='dummy'
    if not args.visible:os.environ['SDL_VIDEODRIVER']='dummy'
    import pygame
    from fih.app import GameApp
    from fih.config import Config
    from fih.screens.harbor import HarborState
    from fih.screens.abyss import AbyssState
    from tools.legendary_fixture import prepared_progress
    args.output.mkdir(parents=True,exist_ok=True)
    captures=[]
    with tempfile.TemporaryDirectory() as directory:
        app=GameApp(Config(audio_enabled=False,save_path=Path(directory)/'progress.json'))
        try:
            def capture(name):
                pygame.event.pump();app.render();app.capture(args.output/(name+'.png'));captures.append(name)
            for hour,name in ((8,'morning'),(14,'afternoon'),(18,'sunset'),(23,'night')):
                with patch('fih.menu_background.datetime') as clock:
                    clock.now.return_value.hour=hour;capture('menu-'+name)
            for region in app.data.levels:
                p=app.progress=prepared_progress(app.data,region)
                app.states.reset(AbyssState(app) if region=='final_boss' else HarborState(app))
                shore=app.states.current;shore.notice_time=0
                posts=[prop for prop in app.world.map['props'] if prop['layer']=='occluder' and any(word in prop['asset'] for word in ('lantern','brazier'))]
                position=(posts[-1]['x']+2 if posts else app.world.map['spawn'][0])
                low,high=app.world.map['walk_bounds'];position=max(low,min(high,position))
                shore.player.x=p.player_x=position;shore.camera=app.world.camera_for(position)
                for minutes,name in ((720,'day'),(1260,'night')):
                    p.time_minutes=minutes
                    for seed in range(500):
                        p.weather_seed=seed
                        if shore.time.weather=='clear':break
                    shore.status_detail=0;capture(region+'-'+name+'-foreground')
                shore.status_detail=2;capture(region+'-night-weather-icons')
                if region=='level_04':
                    shore.player.x=p.player_x=365;shore.camera=app.world.camera_for(365)
                    p.time_minutes=720;capture('patag-waterfall-bridge')
            assert not app.config.save_path.exists()
            report={'driver':pygame.display.get_driver(),'captures':captures,
                    'prepared_unsaved_profiles':True,'menu_real_hour_samples':[8,14,18,23]}
            (args.output/'results.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
            print(json.dumps(report,indent=2))
        finally:app.close()


if __name__=='__main__':main()
