"""Actual-engine seasonal scenery contacts, HUD checks and render timings."""
import argparse
import json
import os
from pathlib import Path
import sys
import tempfile
import time
from unittest.mock import PropertyMock,patch

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
os.environ.setdefault('SDL_VIDEODRIVER','dummy')
os.environ['SDL_AUDIODRIVER']='dummy'
os.environ['PYGAME_HIDE_SUPPORT_PROMPT']='1'
import pygame
from fih.app import GameApp
from fih.config import Config
from fih.screens.harbor import HarborState
from fih.screens.abyss import AbyssState
from fih.time import WorldClock
from tools.legendary_fixture import prepared_progress


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--region')
    args=parser.parse_args()
    output=ROOT/'artifacts/scenery-cleanup'
    output.mkdir(parents=True,exist_ok=True)
    records=[]
    with tempfile.TemporaryDirectory() as directory:
        app=GameApp(Config(audio_enabled=False,save_path=Path(directory)/'progress.json'))
        try:
            for region in app.data.levels:
                if args.region and region!=args.region:continue
                progress=app.progress=prepared_progress(app.data,region)
                app.states.reset(AbyssState(app) if region=='final_boss' else HarborState(app))
                shore=app.states.current;shore.notice_time=0
                low,high=app.world.map['walk_bounds']
                zone=app.world.map['fishing_zones'][0]
                positions=(app.world.map['spawn'][0],zone['x_min']+8,high)
                contact=pygame.Surface((480*3,270*4))
                for row,(day,minutes,label) in enumerate(((1,720,'spring-day'),(6,720,'summer-day'),
                                                          (11,1110,'autumn-sunset'),(16,1260,'winter-night'))):
                    progress.day,progress.time_minutes=day,minutes
                    # Clear inspection lighting isolates silhouette/placement;
                    # the normal weather verifier exercises rain/storm/fog.
                    with patch.object(WorldClock,'weather_blend',new_callable=PropertyMock,return_value=('clear','clear',0)):
                        for column,x in enumerate(positions):
                            shore.player.x=progress.player_x=max(low,min(high,x))
                            shore.camera=app.world.camera_for(shore.player.x)
                            pygame.event.pump()
                            start=time.perf_counter()
                            app.world.draw(app.canvas,25,shore.camera,shore.player,shore.scene_phase,clock=shore.environment_clock)
                            elapsed=(time.perf_counter()-start)*1000
                            name=f'{region}-{label}-{column}.png'
                            pygame.image.save(app.canvas,str(output/name))
                            contact.blit(app.canvas,(column*480,row*270))
                            records.append({'region':region,'condition':label,'camera':shore.camera,'capture':name,'render_ms':round(elapsed,3)})
                        if row==0:
                            app.render();app.capture(output/(region+'-hud.png'))
                pygame.image.save(contact,str(output/(region+'-contact.png')))
            assert not app.config.save_path.exists()
            (output/(args.region+'-results.json' if args.region else 'results.json')).write_text(json.dumps({
                'engine':'GameApp / HarborWorld','internal_size':[480,270],
                'ui_hidden_only_in_inspection':True,'isolated_unsaved_profiles':True,'views':records},indent=2)+'\n',encoding='utf-8')
            print(f'{len(records)} seasonal engine views and HUD captures; save untouched.')
        finally:app.close()


if __name__=='__main__':main()
