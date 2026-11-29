"""Prepared visual scenes plus real Windows mixer and sound-settings checks."""
import argparse
import json
import os
from pathlib import Path
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--visible', action='store_true')
    parser.add_argument('--output', type=Path, default=ROOT / 'artifacts/atmosphere/visuals')
    args = parser.parse_args()
    os.environ['PYGAME_HIDE_SUPPORT_PROMPT'] = '1'
    if not args.visible:
        os.environ['SDL_VIDEODRIVER'] = 'dummy'
        os.environ['SDL_AUDIODRIVER'] = 'dummy'
    import pygame
    from fih.app import GameApp
    from fih.config import Config
    from fih.screens.harbor import HarborState
    from fih.screens.abyss import AbyssState
    from fih.screens.overlays import SoundState
    from tools.legendary_fixture import prepared_progress
    args.output.mkdir(parents=True, exist_ok=True)
    captures, cues = [], []
    with tempfile.TemporaryDirectory() as directory:
        config = Config(save_path=Path(directory) / 'progress.json')
        app = GameApp(config)
        try:
            def capture(name):
                pygame.event.pump()
                app.render()
                app.capture(args.output / (name + '.png'))
                captures.append(name)
            def shore(region='level_01'):
                app.progress = prepared_progress(app.data, region)
                app.progress.player_x = 645
                app.states.reset(AbyssState(app) if region == 'final_boss' else HarborState(app))
                app.states.current.notice_time = 0
                return app.states.current
            current = shore()
            for minutes in (300, 480, 720, 960, 1110, 1260):
                app.progress.time_minutes = minutes
                current.update_music()
                capture('phase-' + current.time.phase)
            for weather in ('clear', 'cloudy', 'drizzle', 'fog'):
                found = False
                for day in range(1, 57):
                    for minutes in (420, 780, 1140):
                        app.progress.day, app.progress.time_minutes = day, minutes
                        if current.time.weather == weather:
                            found = True
                            break
                    if found: break
                assert found
                capture('weather-' + weather)
                before = pygame.image.tobytes(app.canvas, 'RGB')
                current.update(1)
                app.render()
                if weather in ('drizzle', 'fog'):
                    assert pygame.image.tobytes(app.canvas, 'RGB') != before
            for region in list(app.data.levels)[:5]:
                current = shore(region)
                app.progress.day, app.progress.time_minutes = 35, 960
                capture(region + '-autumn-season')
            shore('final_boss')
            capture('abyss-fixed-night')
            assert app.states.current.environment_clock is None
            audio = app.audio
            audio.play_music('balaring_harbor')
            audio.play_ambience('ocean_waves')
            # Let SDL's fade complete: the old code jumped to full volume here.
            for _ in range(140):
                pygame.event.pump()
                pygame.time.wait(10)
            mix = {'music_gain': audio.music_volume(), 'wave_gain': audio.effective_volume('ocean_waves'),
                   'wave_channel_gain': audio.ambient_channel.get_volume(),
                   'wave_sound_gain': audio.sound('ocean_waves').get_volume()}
            assert mix['wave_channel_gain'] == 1
            assert abs(mix['wave_sound_gain'] - mix['wave_gain']) < .01
            for rarity in audio.CATCH_SOUNDS:
                channel = audio.catch(rarity)
                assert channel.get_busy()
                deadline = pygame.time.get_ticks() + 5000
                while channel.get_busy() and pygame.time.get_ticks() < deadline:
                    pygame.event.pump()
                    pygame.time.wait(10)
                assert not channel.get_busy()
                audio.update()
                assert not audio.catch_ducking
                assert abs(pygame.mixer.music.get_volume() - audio.music_volume()) < .01
                cues.append(rarity)
            screen = SoundState(app)
            app.states.push(screen)
            capture('sound-soft-defaults')
            screen.set_level('music', .35)
            screen.set_level('ambience', .20)
            capture('sound-adjusted')
            app.close()
            app = GameApp(config)
            assert app.audio.levels['music'] == .35 and app.audio.levels['ambience'] == .20
            app.states.push(SoundState(app))
            capture('sound-profile-restored')
            for offset in range(0, len(captures), 6):
                group = captures[offset:offset + 6]
                sheet = pygame.Surface((960, ((len(group) + 1) // 2) * 290))
                sheet.fill((37, 39, 42))
                for index, name in enumerate(group):
                    x, y = index % 2 * 480, index // 2 * 290
                    sheet.blit(app.ui.small.render(name, False, (245, 230, 204)), (x + 6, y + 4))
                    sheet.blit(pygame.image.load(str(args.output / (name + '.png'))), (x, y + 20))
                pygame.image.save(sheet, str(args.output / f'contact-{offset // 6 + 1}.png'))
            report = {'driver': pygame.display.get_driver(), 'prepared_progress': True,
                      'mix': mix, 'rarity_cues_completed': cues, 'preferences_restored': True,
                      'day_minutes': 1440 / .8 / 60, 'captures': captures, 'subjective_listening': False}
            (args.output / 'results.json').write_text(json.dumps(report, indent=2), encoding='utf-8')
            print(json.dumps(report, indent=2))
        finally:
            app.close()


if __name__ == '__main__':
    main()
