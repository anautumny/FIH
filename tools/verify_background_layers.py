"""Render real-engine camera/sky-transition samples without touching a save."""
import json
import os
from pathlib import Path
import sys
import tempfile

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
from tools.legendary_fixture import prepared_progress


def main():
    output=ROOT/'artifacts/background-layer-fix'
    output.mkdir(parents=True,exist_ok=True)
    records=[]
    with tempfile.TemporaryDirectory() as directory:
        app=GameApp(Config(audio_enabled=False,save_path=Path(directory)/'progress.json'))
        try:
            for region in app.data.levels:
                progress=app.progress=prepared_progress(app.data,region)
                app.states.reset(AbyssState(app) if region=='final_boss' else HarborState(app))
                shore=app.states.current
                sheet=pygame.Surface((480*3,270*4))
                for row,minutes in enumerate((720,1110,1155,1260)):
                    progress.time_minutes=minutes
                    for seed in range(500):
                        progress.weather_seed=seed
                        if shore.time.weather=='clear':break
                    for column,requested_camera in enumerate((0,240,480)):
                        camera=min(requested_camera,max(0,app.world.map['world_size'][0]-480))
                        pygame.event.pump()
                        low,high=app.world.map['walk_bounds']
                        shore.player.x=max(low,min(high,camera+240))
                        app.world.draw(app.canvas,25,camera,shore.player,shore.scene_phase,clock=shore.environment_clock)
                        name=f'{region}-{minutes}-{camera}.png'
                        if region!='final_boss' or column==0:
                            pygame.image.save(app.canvas,str(output/name))
                            records.append({'region':region,'minutes':minutes,'camera':camera,'capture':name})
                        sheet.blit(app.canvas,(column*480,row*270))
                pygame.image.save(sheet,str(output/(region+'-contact.png')))
            assert not app.config.save_path.exists()
            (output/'results.json').write_text(json.dumps({'engine':'GameApp / HarborWorld',
                'ui_hidden_only_in_preview':True,'isolated_unsaved_profiles':True,'captures':records},indent=2)+'\n',encoding='utf-8')
            print(f'{len(records)} actual-engine captures across all six regions; no save written.')
        finally:app.close()


if __name__=='__main__':main()
