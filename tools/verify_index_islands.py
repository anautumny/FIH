"""Isolated prepared-save UI checks for hidden islands and index view selection."""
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
    parser.add_argument('--output', type=Path, default=ROOT / 'artifacts/index-islands')
    args = parser.parse_args()
    os.environ['PYGAME_HIDE_SUPPORT_PROMPT'] = '1'
    if not args.visible:
        os.environ['SDL_VIDEODRIVER'] = 'dummy'
        os.environ['SDL_AUDIODRIVER'] = 'dummy'
    import pygame
    from fih.app import GameApp
    from fih.config import Config, viewport
    from fih.save import Progress
    from fih.screens.harbor import HarborState
    from fih.screens.index import FishIndexState

    args.output.mkdir(parents=True, exist_ok=True)
    captures = []
    with tempfile.TemporaryDirectory() as directory:
        app = GameApp(Config(save_path=Path(directory) / 'progress.json', audio_enabled=False))
        try:
            def press(key):
                app.handle_events([pygame.event.Event(pygame.KEYDOWN, key=key),
                                   pygame.event.Event(pygame.KEYUP, key=key)])

            def click(rect):
                x, y, width, height = viewport(app.window.get_size())
                pos = (x + rect.centerx * width // 480, y + rect.centery * height // 270)
                app.handle_events([pygame.event.Event(pygame.MOUSEBUTTONDOWN, button=1, pos=pos)])

            def capture(name):
                pygame.event.pump()
                app.render()
                app.capture(args.output / (name + '.png'))
                captures.append(name)

            app.progress = Progress(discoveries={'sardine': 2})
            app.states.reset(HarborState(app))
            press(pygame.K_b)
            index = app.states.current
            assert isinstance(index, FishIndexState)
            capture('01-current-island')
            click(index.scope_rects[1])
            assert all(row['name'] == '???' for row in index.rows[1:])
            capture('02-all-islands-locked')
            press(pygame.K_DOWN)
            press(pygame.K_RETURN)
            assert index.island_list and index.region == 'level_01'
            capture('03-locked-index-blocked')
            press(pygame.K_END)
            click(index.action_buttons()[0][0])
            assert index.island_list
            capture('04-final-island-hidden')

            # Prepared UI ownership only; no player save or earned progression is modified.
            app.progress.unlocked_regions.append('level_02')
            click(index.scope_rects[1])
            assert index.rows[1]['name'] == app.data.levels['level_02']['name']
            assert all(row['name'] == '???' for row in index.rows[2:])
            capture('05-one-more-island-unlocked')
            press(pygame.K_DOWN)
            click(index.action_buttons()[0][0])
            assert index.region == 'level_02' and not index.island_list
            assert app.progress.current_region == 'level_01'
            capture('06-browse-unlocked-island')
            press(pygame.K_END)
            press(pygame.K_RIGHT)
            capture('07-unlocked-fish-hints')
            press(pygame.K_ESCAPE)
            assert index.island_list and index.selected == 1
            press(pygame.K_TAB)
            assert index.region == 'level_01' and index.scope == 'current'
            capture('08-return-to-current-island')
            press(pygame.K_b)
            assert isinstance(app.states.current, HarborState)
            report = {'driver': pygame.display.get_driver(), 'locked_indices_blocked': True,
                      'locked_names_and_hints_hidden': True, 'scope_mouse_and_keyboard': True,
                      'new_unlock_revealed': True, 'browsing_does_not_travel': True, 'captures': captures}
            (args.output / 'results.json').write_text(json.dumps(report, indent=2), encoding='utf-8')
            print(json.dumps(report, indent=2))
        finally:
            app.close()


if __name__ == '__main__':
    main()
