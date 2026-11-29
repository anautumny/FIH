"""Engine previews and real reels/battles using isolated prepared QA saves."""
from collections import defaultdict
import json
import os
from pathlib import Path
import random
import sys
import tempfile
from unittest.mock import patch
import wave

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
os.environ.setdefault('SDL_VIDEODRIVER','dummy');os.environ['SDL_AUDIODRIVER']='dummy';os.environ['PYGAME_HIDE_SUPPORT_PROMPT']='1'


def main():
    import pygame
    from fih.app import GameApp
    from fih.config import Config
    from fih.screens.harbor import HarborState
    from fih.screens.fishing import FishingState
    from fih.screens.boss import BossState
    from fih.screens.overlays import RegionUnlockedState
    from tools.legendary_fixture import prepared_progress
    from tools.global_catch_fixture import prepare_optional_roll
    from tools.legendary_encounter import fish_for_boss
    from tools.fishing_pilot import shake_input
    from tools.playthrough import boss_input
    from tools.inspect_environment_depth import animated_png
    output=ROOT/'artifacts/catch-flow-update/engine';output.mkdir(parents=True,exist_ok=True)
    captures=[];cases=[]
    with tempfile.TemporaryDirectory() as directory:
        app=GameApp(Config(save_path=Path(directory)/'progress.json'))
        try:
            keys=defaultdict(bool)
            def press(key):app.handle_events([pygame.event.Event(pygame.KEYDOWN,key=key),pygame.event.Event(pygame.KEYUP,key=key)])
            def capture(name):
                pygame.event.pump();app.render();app.capture(output/(name+'.png'));captures.append(name)
            def locate(shore,spot):
                zone=next(z for z in app.world.map['fishing_zones'] if z['id']==spot)
                shore.player.x=app.progress.player_x=(zone['x_min']+zone['x_max'])/2
                shore.camera=app.world.camera_for(shore.player.x)
            def land(state,prefix):
                press(pygame.K_SPACE);assert state.session.state=='reeling'
                capture(prefix+'-ready');state.session.reel.rng=random.Random(733)
                frames=[]
                for frame in range(24000):
                    reel=state.session.reel
                    if state.session.rod['id']=='wooden_rod' and state.session.species['kind']=='secret':
                        keys[pygame.K_SPACE]=reel.bar_y+reel.velocity*.25>reel.fish_y+reel.fish_velocity*.1
                    else:
                        keys[pygame.K_SPACE]=reel.bar_y+reel.velocity*.2>reel.fish_y
                    app.states.update(1/120)
                    if frame<360 and frame%2==0:
                        app.render();frames.append(pygame.image.tobytes(app.canvas,'RGBA'))
                    if frame==240:capture(prefix+'-active')
                    if state.session.state in ('caught','escaped'):break
                assert state.session.state=='caught',(prefix,state.session.state)
                keys.clear();app.states.update(1.02);capture(prefix+'-caught')
                animated_png(output/(prefix+'.apng'),frames,(480,270),fps=60)
                if app.states.current is state:press(pygame.K_RETURN)
            with patch('pygame.key.get_pressed',return_value=keys):
                for id,region in (('anchovy','level_01'),('sir_raffishington','level_05'),('brep_ni_raffy','level_01')):
                    p=app.progress=prepared_progress(app.data,region)
                    p.equipped_rod='wooden_rod';p.inventory_fish=[];p.discoveries.pop(id,None)
                    app.states.reset(HarborState(app));shore=app.states.current
                    spot=app.data.fish[id]['spot_id'] if id!='brep_ni_raffy' else 'harbor_pier'
                    locate(shore,spot);state=FishingState(app,shore,spot);app.states.push(state)
                    if id!='anchovy':prepare_optional_roll(state.session,id,shore.time.period)
                    else:
                        state.session.state='shaking';state.session.shake.hits=state.session.shake.required
                        state.session.rng=random.Random(733)
                        # Explicit species fixture; normal weight and reel rules still run.
                        state.session.rng.choices=lambda *_:[app.data.fish[id]]
                    app.states.update(1/120)
                    assert state.session.species['id']==id
                    capture(id+'-bite');land(state,id)
                    assert p.inventory_fish[-1]['weight_kg']<=3
                    assert app.saves.load().inventory_fish[-1]==p.inventory_fish[-1]
                    cases.append({'fish':id,'rod':'wooden_rod','kg':p.inventory_fish[-1]['weight_kg'],'real_reel_landed':True})

                p=app.progress=prepared_progress(app.data)
                p.discoveries.clear();app.states.reset(HarborState(app));shore=app.states.current
                locate(shore,'legendary_pier')
                for attempt in range(2):
                    battle,casts,_=fish_for_boss(app,'ancient_catfish',keys,seed=31)
                    assert not p.completed_regions
                    if attempt==0:capture('boss-before-index-attack')
                    reel_captured=False
                    for frame in range(60000):
                        keys.clear();mx,my,held=boss_input(battle.encounter)
                        keys[pygame.K_a]=mx<0;keys[pygame.K_d]=mx>0
                        keys[pygame.K_w]=my<0;keys[pygame.K_s]=my>0;keys[pygame.K_SPACE]=held
                        app.states.update(1/120)
                        if battle.encounter.state=='reel' and not reel_captured:
                            capture('boss-before-index-reel' if attempt==0 else 'repeat-boss-reel');reel_captured=True
                        if battle.encounter.state in ('captured','escaped'):break
                    assert battle.encounter.state=='captured'
                    assert app.states.current is shore and not p.completed_regions
                    if attempt==0:gold=p.gold
                    else:assert p.gold==gold
                    capture('early-boss-caught' if attempt==0 else 'repeat-boss-caught')
                assert p.discoveries['ancient_catfish']==2
                cases.append({'early_boss_real_battles_won':2,'regular_discoveries':sum(f['kind']=='regular' and f['id'] in p.discoveries for f in app.data.fish.values()),'one_time_gold':gold,'unlocks_before_full_index':p.unlocked_regions[:]})
                # Prepared remaining collection; land the last entry through the real reel.
                for f in app.data.regional_fish('level_01'):
                    if f['kind']=='regular' and f['id']!='anchovy':p.discoveries[f['id']]=1
                locate(shore,'harbor_pier');state=FishingState(app,shore,'harbor_pier');app.states.push(state)
                state.session.state='shaking';state.session.shake.hits=state.session.shake.required
                state.session.rng=random.Random(733);state.session.rng.choices=lambda *_:[app.data.fish['anchovy']]
                app.states.update(1/120);land(state,'last-index-fish')
                assert isinstance(app.states.current,RegionUnlockedState)
                assert app.saves.load().unlocked_regions==['level_01','level_02']
                capture('last-regular-unlocks-island');app.states.pop()

                state=FishingState(app,shore,'harbor_pier');app.states.push(state)
                state.session.state='shaking';state.session.shake.hits=state.session.shake.required
                state.session.rng=random.Random(733);app.states.update(1/120);press(pygame.K_SPACE)
                keys.clear()
                for _ in range(4000):
                    app.states.update(1/120)
                    if state.session.state=='escaped':break
                assert state.session.state=='escaped'
                capture('fish-got-away-snap');app.states.update(.61)
                assert app.states.current is shore
                capture('fish-got-away-text')

            # Actual cached playback data, separated by silence for listening QA.
            audio=app.audio;rate,_,channels=pygame.mixer.get_init();parts=[];cue_times=[];cursor=0
            for kind,mapping in (('Bite',audio.BITE_SOUNDS),('Catch',audio.CATCH_SOUNDS),('Escape',{'snap':'escape_snap'})):
                for rarity,key in mapping.items():
                    raw=audio.sound(key).get_raw();cue_times.append({'seconds':round(cursor/rate,3),'cue':f'{kind}: {rarity}'})
                    parts.append(raw);parts.append(bytes(round(rate*.3)*channels*2));cursor+=len(raw)//(channels*2)+round(rate*.3)
            with wave.open(str(output/'rarity-audio-preview.wav'),'wb') as stream:
                stream.setparams((channels,2,rate,0,'NONE','not compressed'));stream.writeframes(b''.join(parts))
            report={'prepared_progress_and_selected_species_fixtures':True,'production_rules_unchanged_by_tool':True,
                'temporary_save_only':True,'cases':cases,'captures':captures,'audio_cues':cue_times,
                'last_regular_unlock_verified':True,'non_modal_escape_verified':True}
            (output/'results.json').write_text(json.dumps(report,indent=2)+'\n')
            print(json.dumps(report,indent=2))
        finally:app.close()


if __name__=='__main__':main()
