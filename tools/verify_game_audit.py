"""Real-engine captures of error recovery and guarded transaction inputs."""
import json
import os
from pathlib import Path
import sys
import tempfile
from unittest.mock import patch

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
os.environ.setdefault('SDL_VIDEODRIVER','dummy')
os.environ['SDL_AUDIODRIVER']='dummy'
os.environ['PYGAME_HIDE_SUPPORT_PROMPT']='1'


def main():
    import pygame
    from fih.app import GameApp
    from fih.config import Config
    from fih.screens.economy import EconomyState
    from fih.screens.overlays import SaveErrorState
    output=ROOT/'artifacts/game-audit/recovery';output.mkdir(parents=True,exist_ok=True)
    captures=[]
    with tempfile.TemporaryDirectory() as directory:
        path=Path(directory)/'progress.json';path.write_text('{broken',encoding='utf-8')
        (Path(directory)/'sound-settings.json').write_text(json.dumps({'master':10**500}),encoding='utf-8')
        app=GameApp(Config(audio_enabled=False,save_path=path))
        try:
            def press(key,repeat=False):app.handle_events([pygame.event.Event(pygame.KEYDOWN,key=key,repeat=repeat)])
            def capture(name):
                pygame.event.pump();app.render();app.capture(output/(name+'.png'));captures.append(name)
            capture('01-corrupt-save-notice')
            assert app.states.current.save_notice and app.sound_settings.error
            press(pygame.K_RETURN);press(pygame.K_RETURN)
            backup=list(path.parent.glob('progress.broken-*.json'))
            assert len(backup)==1 and backup[0].read_text()=='{broken'
            p=app.progress;p.gold=1000  # Prepared UI probe, not an earned journey.
            app.states.push(EconomyState(app,'bait'))
            bait=app.states.current.rows[0]['id'];press(pygame.K_RETURN)
            after=(p.gold,p.bait_quantities[bait])
            press(pygame.K_RETURN,True);press(pygame.K_RETURN,True)
            assert (p.gold,p.bait_quantities[bait])==after
            capture('02-one-bait-purchase');press(pygame.K_ESCAPE)
            p.inventory_fish=[{'fish_id':'sardine','weight_kg':.2},{'fish_id':'sardine','weight_kg':.3}]
            p.discoveries={'sardine':2}
            app.states.push(EconomyState(app,'sell'));press(pygame.K_RETURN)
            after_gold=p.gold;press(pygame.K_RETURN,True)
            assert p.gold==after_gold and len(p.inventory_fish)==1
            capture('03-one-fish-sale');press(pygame.K_ESCAPE)
            before=path.read_bytes()
            with patch('fih.save.os.replace',side_effect=OSError('simulated full drive')):
                for _ in range(3):app.request_quit()
                assert app.running and len(app.states.stack)==2
                press(pygame.K_F1);app.request_quit()
                assert sum(isinstance(state,SaveErrorState) for state in app.states.stack)==1
                press(pygame.K_F1);capture('04-single-save-error')
                assert path.read_bytes()==before
            press(pygame.K_ESCAPE);capture('05-recovered-shore')
            app.request_quit();assert not app.running
            assert app.saves.load().gold==p.gold
            report={'engine':'GameApp / real UI handlers','captures':captures,
                'prepared_transaction_fixtures':True,'temporary_saves_only':True,
                'bad_sound_settings_booted':True,'corrupt_adventure_original_backed_up':True,
                'repeat_purchase_and_sale_ignored':True,'save_failure_modal_deduplicated':True,
                'failed_write_kept_previous_file':True,'successful_retry_persisted_progress':True}
            (output/'results.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8')
            print(json.dumps(report,indent=2))
        finally:app.close()


if __name__=='__main__':main()
