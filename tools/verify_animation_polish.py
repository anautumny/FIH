"""Actual-engine 60 FPS animation clips; original assets and isolated saves."""
from collections import defaultdict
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
    from fih.config import Config
    from fih.save import Progress
    from fih.screens.harbor import HarborState
    from fih.screens.fishing import FishingState
    from fih.screens.boss import BossState
    from tools.fishing_pilot import shake_input
    from tools.legendary_fixture import prepared_progress
    from tools.inspect_environment_depth import animated_png
    output=ROOT/'artifacts/animation-polish/engine';output.mkdir(parents=True,exist_ok=True)
    captures=[];clips=[];cases=[]
    with tempfile.TemporaryDirectory() as directory:
        app=GameApp(Config(audio_enabled=False,save_path=Path(directory)/'progress.json'))
        try:
            keys=defaultdict(bool)
            def press(key):app.handle_events([pygame.event.Event(pygame.KEYDOWN,key=key),pygame.event.Event(pygame.KEYUP,key=key)])
            def capture(name):
                pygame.event.pump();app.render();app.capture(output/(name+'.png'));captures.append(name)
            def record(name,seconds,pilot=False):
                frames=[]
                count=round(seconds*60)
                for frame in range(count):
                    state=app.states.current
                    if pilot and isinstance(state,FishingState) and state.session.state=='reeling':
                        reel=state.session.reel;keys[pygame.K_SPACE]=reel.bar_y+reel.velocity*.2>reel.fish_y
                    pygame.event.pump();app.states.update(1/60);app.render()
                    frames.append(pygame.image.tobytes(app.canvas,'RGBA'))
                    if frame in (0,count//2,count-1):
                        label=f'{name}-{frame:03}'
                        app.capture(output/(label+'.png'));captures.append(label)
                animated_png(output/(name+'.apng'),frames,(480,270),fps=60)
                if 'cast-land' in name:
                    sheet=pygame.Surface((1320,540));sheet.fill((125,151,148))
                    for index,frame in enumerate((0,4,8,12,16,21)):
                        image=pygame.image.frombytes(frames[frame],(480,270),'RGBA')
                        x,y=(index%3)*440,(index//3)*270
                        sheet.blit(app.ui.small.render(f'{frame/60:.2f}s',False,(52,37,31)),(x+4,y+3))
                        view=image.subsurface((130,100,220,125))
                        sheet.blit(pygame.transform.scale(view,(440,250)),(x,y+16))
                    pygame.image.save(sheet,str(output/(name+'-frames.png')))
                clips.append({'file':name+'.apng','fps':60,'seconds':seconds,'frames':count})

            with patch('pygame.key.get_pressed',return_value=keys):
                for character,facing in (('boy',1),('girl',-1)):
                    keys.clear()
                    p=app.progress=Progress(character=character,player_x=645,weather_seed=733)
                    app.states.reset(HarborState(app));shore=app.states.current
                    keys[pygame.K_d if facing>0 else pygame.K_a]=True
                    record(character+'-rod-walk',1.2)
                    keys.clear();shore.player.stop();shore.player.x=p.player_x=645
                    shore.camera=app.world.camera_for(645);shore.player.facing=facing
                    press(pygame.K_f);fishing=app.states.current
                    assert isinstance(fishing,FishingState)
                    fishing.session.rng.seed(2)
                    record(character+'-cast-land',.7)
                    assert fishing.session.state=='shaking'
                    for _ in range(3000):
                        shake_input(app);app.states.update(1/120)
                        if fishing.session.state=='bite':break
                    assert fishing.session.state=='bite'
                    press(pygame.K_SPACE)
                    record(character+'-ready-and-reel',3,pilot=True)
                    for _ in range(12000):
                        reel=fishing.session.reel;keys[pygame.K_SPACE]=reel.bar_y+reel.velocity*.2>reel.fish_y
                        app.states.update(1/120)
                        if fishing.session.state in ('caught','escaped'):break
                    assert fishing.session.state=='caught'
                    keys.clear();record(character+'-catch-lift',1.1)
                    assert p.inventory_fish
                    press(pygame.K_RETURN);press(pygame.K_BACKQUOTE);press(pygame.K_RETURN)
                    assert shore.player.held_fish_id
                    keys[pygame.K_d if facing>0 else pygame.K_a]=True
                    record(character+'-held-catch-walk',1.2)
                    keys.clear();shore.player.stop();shore.player.x=p.player_x=645;shore.camera=app.world.camera_for(645)
                    press(pygame.K_1);press(pygame.K_f)
                    app.states.update(.4);press(pygame.K_f)
                    record(character+'-empty-line-retrieve',.6)
                    assert app.states.current is shore and shore.using_rod
                    press(pygame.K_f);fishing=app.states.current;fishing.session.rng.seed(7)
                    for _ in range(3000):
                        shake_input(app);app.states.update(1/120)
                        if fishing.session.state=='bite':break
                    assert fishing.session.state=='bite';press(pygame.K_SPACE)
                    for _ in range(12000):
                        app.states.update(1/120)
                        if fishing.session.state in ('caught','escaped'):break
                    assert fishing.session.state=='escaped'
                    record(character+'-escaped-recovery',1)
                    cases.append({'character':character,'facing':facing,'real_catch_landed':True,
                        'real_escape':True,'empty_retrieval':True,'held_catch_walk':True})
                keys.clear();app.progress=prepared_progress(app.data)
                app.states.reset(HarborState(app));battle=BossState(app,app.states.current,'ancient_catfish')
                app.states.push(battle);record('boss-attack-animation',2)
                battle.encounter.elapsed=battle.encounter.duration
                app.states.update(1/120)
                assert battle.encounter.state=='reel' and battle.clip_time==0
                capture('boss-reel-clip-start')
            report={'engine':'GameApp / original assets / original reeling physics',
                'temporary_saves_only':True,'native_canvas':[480,270],'cases':cases,
                'clips':clips,'captures':captures,'production_animation_uses_no_rng':True,
                'boss_is_a_prepared_visual_fixture':True}
            (output/'results.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8')
            print(json.dumps({'clips':len(clips),'captures':len(captures),'characters':len(cases),'fps':60},indent=2))
        finally:app.close()


if __name__=='__main__':main()
