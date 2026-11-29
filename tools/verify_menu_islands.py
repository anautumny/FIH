"""Native first-play and saved-adventure island selection from both menus."""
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
    parser.add_argument('--output', type=Path, default=ROOT / 'artifacts/menu-islands')
    args = parser.parse_args()
    os.environ['PYGAME_HIDE_SUPPORT_PROMPT'] = '1'
    if not args.visible:
        os.environ['SDL_VIDEODRIVER'] = 'dummy'
        os.environ['SDL_AUDIODRIVER'] = 'dummy'
    import pygame
    from fih.app import GameApp
    from fih.config import Config, viewport
    from fih.screens.main_menu import MainMenuState
    from fih.screens.character import CharacterSelectState
    from fih.screens.harbor import HarborState
    from fih.screens.sea_chart import SeaChartState
    from tools.legendary_fixture import prepared_progress

    args.output.mkdir(parents=True, exist_ok=True)
    captures = []
    with tempfile.TemporaryDirectory() as directory:
        path = Path(directory) / 'progress.json'
        app = GameApp(Config(save_path=path, audio_enabled=False))
        try:
            def press(key):
                app.handle_events([pygame.event.Event(pygame.KEYDOWN, key=key), pygame.event.Event(pygame.KEYUP, key=key)])

            def click(rect):
                x, y, w, h = viewport(app.window.get_size())
                app.handle_events([pygame.event.Event(pygame.MOUSEBUTTONDOWN, button=1,
                    pos=(x + rect.centerx * w // 480, y + rect.centery * h // 270))])

            def choose(label):
                menu = app.states.current.menu
                click(next(rect for rect, item in zip(menu.rects, menu.items) if item.label == label))

            def capture(name):
                pygame.event.pump()
                app.render()
                app.capture(args.output / (name + '.png'))
                captures.append(name)

            capture('01-first-play-menu-islands')
            choose('Islands')
            chart = app.states.current
            assert isinstance(chart, SeaChartState) and app.progress is None and not path.exists()
            capture('02-first-play-islands-locked')
            click(chart.rects[1])
            assert app.states.current is chart and not path.exists()
            capture('03-locked-island-blocked')
            press(pygame.K_ESCAPE)
            choose('Islands')
            click(app.states.current.rects[0])
            assert isinstance(app.states.current, CharacterSelectState) and not path.exists()
            capture('04-island-start-chooses-angler')
            press(pygame.K_RIGHT)
            press(pygame.K_RETURN)
            assert isinstance(app.states.current, HarborState)
            # Prepared second-island progression only for UI/travel validation.
            p = prepared_progress(app.data, 'level_02')
            p.character, p.gold, p.player_x = 'girl', 456, 200
            assert app.saves.save(p)
            app.states.reset(MainMenuState(app))
            capture('05-saved-menu-islands')
            choose('Islands')
            chart = app.states.current
            capture('06-unlocked-destinations')
            current_marker = chart.marker_rect.copy()
            chart.selected = 0
            capture('06b-highlight-does-not-move-character')
            assert chart.marker_rect == current_marker and chart.current_index == 1
            click(chart.rects[0])
            assert app.progress.current_region == 'level_01' and len(app.states.stack) == 1
            assert app.progress.gold == 456 and app.progress.character == 'girl'
            capture('07-main-menu-travel-arrived')
            press(pygame.K_ESCAPE)
            capture('08-pause-menu-islands')
            choose('Islands')
            capture('09-pause-island-selector')
            click(app.states.current.rects[1])
            assert app.saves.load().current_region == 'level_02' and len(app.states.stack) == 1
            assert app.progress.discoveries == p.discoveries
            capture('10-pause-menu-travel-arrived')
            press(pygame.K_m)
            assert isinstance(app.states.current, SeaChartState)
            click(app.states.current.back_rect)
            assert isinstance(app.states.current, HarborState)
            for region in ('level_04', 'level_05', 'final_boss'):
                prepared = prepared_progress(app.data, region)
                prepared.character = 'girl'
                app.states.push(SeaChartState(app, progress=prepared))
                capture('11-map-marker-' + region)
                assert app.states.current.marker_rect.midbottom == app.states.current.rects[app.states.current.current_index].center
                press(pygame.K_ESCAPE)
            report = {'driver': pygame.display.get_driver(), 'fresh_preview_does_not_create_save': True,
                'first_island_starts_character_selection': True, 'locked_islands_rejected': True,
                'main_and_pause_menu_travel': True, 'progress_and_gear_preserved': True,
                'm_shortcut_preserved': True, 'captures': captures}
            report['island_art_and_current_character_marker'] = True
            (args.output / 'results.json').write_text(json.dumps(report, indent=2), encoding='utf-8')
            print(json.dumps(report, indent=2))
        finally:
            app.close()


if __name__ == '__main__':
    main()
