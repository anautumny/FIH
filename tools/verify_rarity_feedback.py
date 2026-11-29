"""Actual-engine rarity color/audio previews; isolated visual fixtures only."""
import json
import os
from pathlib import Path
import sys
import tempfile
import wave

ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
os.environ.setdefault('SDL_VIDEODRIVER','dummy');os.environ['SDL_AUDIODRIVER']='dummy';os.environ['PYGAME_HIDE_SUPPORT_PROMPT']='1'


def main():
    import pygame
    from fih.app import GameApp
    from fih.config import Config
    from fih.rarity import COLORS,rarity_color
    from fih.save import Progress
    from fih.screens.harbor import HarborState
    from fih.screens.fishing import FishingState
    from fih.screens.fish_inventory import FishInventoryState
    from fih.screens.index import FishIndexState
    from tools.inspect_environment_depth import animated_png
    output=ROOT/'artifacts/rarity-feedback/engine';output.mkdir(parents=True,exist_ok=True)
    captures=[];native={};cues=[]
    with tempfile.TemporaryDirectory() as directory:
        app=GameApp(Config(save_path=Path(directory)/'progress.json'))
        try:
            p=app.progress=Progress(player_x=645)
            app.states.reset(HarborState(app));shore=app.states.current
            samples={rarity:next(f for f in app.data.fish.values() if f['rarity']==rarity) for rarity in COLORS}
            def capture(name):
                app.render();app.capture(output/(name+'.png'));captures.append(name);native[name]=app.canvas.copy()
            for rarity,fish in samples.items():
                state=FishingState(app,shore,'harbor_pier');app.states.push(state)
                state.session.state='bite';state.session.species=fish
                state.fish_image=app.assets.image(fish['sprite']);shore.player.set_action('waiting')
                capture(rarity+'-bite')
                app.audio.bite(rarity)
                shore.record_catch(fish,{'weight_kg':fish['weight_min_kg']},.0012 if rarity=='secret' else .005 if rarity=='trash' else .12)
                if rarity!='legendary':
                    state.session.state='caught';state.session.new_discovery=True
                    state.session.catch={'fish_id':fish['id'],'weight_kg':fish['weight_min_kg']}
                    shore.player.set_action('catch_success');shore.player.action_time=1.1
                    capture(rarity+'-discovery')
                app.states.pop();capture(rarity+'-catch-summary')
                app.audio.catch(rarity)
            p.inventory_fish=[{'fish_id':fish['id'],'weight_kg':fish['weight_min_kg'],'favorite':rarity=='secret'}
                for rarity,fish in samples.items() if rarity!='legendary']
            p.discoveries={catch['fish_id']:1 for catch in p.inventory_fish}
            shore.refresh_hotbar();shore.notice_time=0;capture('hotbar-rarity-strips')
            inventory=FishInventoryState(app,shore);app.states.push(inventory)
            for i,catch in enumerate(p.inventory_fish):
                inventory.selected=i;capture('inventory-'+app.data.fish[catch['fish_id']]['rarity'])
            app.states.pop();index=FishIndexState(app);app.states.push(index);capture('index-known-and-unknown')
            app.states.pop()
            # All seven live alerts next to their named palette; source pixels reused.
            sheet=pygame.Surface((480,70));sheet.fill((69,51,46))
            for i,rarity in enumerate(COLORS):
                x=8+i*67
                alert=app.reeling_panel.secret_alert(0) if rarity=='secret' else app.reeling_panel.alerts[rarity]
                sheet.blit(alert,alert.get_rect(center=(x+30,25)))
                app.ui.outlined_label(sheet,rarity.title(),(x+30,49),app.ui.prompt,center=True,color=rarity_color(rarity))
            # Every inspection enlargement uses one uniform integer scale.
            pygame.image.save(pygame.transform.scale(sheet,(960,140)),str(output/'rarity-alert-colors.png'))
            # Native full-engine bite frames, two seconds for each rarity.
            frames=[]
            for rarity in COLORS:
                raw=pygame.image.tobytes(native[rarity+'-bite'],'RGBA');frames.extend([raw]*30)
            animated_png(output/'all-rarity-bites.apng',frames,(480,270),fps=15)
            rate,_,channels=pygame.mixer.get_init();parts=[];cursor=0
            for category,mapping in (('Bite',app.audio.BITE_SOUNDS),('Catch',app.audio.CATCH_SOUNDS),('Escape',{'snap':'escape_snap'})):
                for rarity,key in mapping.items():
                    raw=app.audio.sound(key).get_raw();cues.append({'seconds':round(cursor/rate,3),'cue':f'{category}: {rarity}'})
                    parts.extend((raw,bytes(round(rate*.4)*channels*2)));cursor+=len(raw)//(channels*2)+round(rate*.4)
            with wave.open(str(output/'rarity-voices.wav'),'wb') as stream:
                stream.setparams((channels,2,rate,0,'NONE','not compressed'));stream.writeframes(b''.join(parts))
            report={'visual_fixtures_only':True,'temporary_save_only':True,'canvas':[480,270],
                'colors':COLORS,'captures':captures,'audio_cues':cues,'source_fish_art_unchanged':True}
            (output/'results.json').write_text(json.dumps(report,indent=2)+'\n')
            print(json.dumps({'captures':len(captures),'rarities':len(COLORS),'audio_cues':len(cues),'temporary_save_only':True}))
        finally:app.close()


if __name__=='__main__':main()
