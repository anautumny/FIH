"""Prepared UI fixtures for all island popups and real mouse travel actions."""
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
    parser.add_argument('--output', type=Path, default=ROOT / 'artifacts/pacing/unlocks')
    args = parser.parse_args()
    os.environ['PYGAME_HIDE_SUPPORT_PROMPT'] = '1'
    if not args.visible:
        os.environ['SDL_VIDEODRIVER'] = 'dummy'
        os.environ['SDL_AUDIODRIVER'] = 'dummy'
    import pygame
    from fih.app import GameApp
    from fih.config import Config, viewport
    from fih.progression import Progression
    from fih.screens.harbor import HarborState
    from fih.screens.overlays import RegionUnlockedState
    from tools.legendary_fixture import prepared_progress
    args.output.mkdir(parents=True, exist_ok=True)
    records = []
    with tempfile.TemporaryDirectory() as directory:
        app = GameApp(Config(save_path=Path(directory) / 'progress.json'))
        try:
            def capture(name):
                pygame.event.pump()
                app.render()
                app.capture(args.output / (name + '.png'))
            def click(rect):
                x, y, width, height = viewport(app.window.get_size())
                pos = (x + rect.centerx * width // 480, y + rect.centery * height // 270)
                app.handle_events([pygame.event.Event(pygame.MOUSEBUTTONDOWN, button=1, pos=pos)])
            levels = list(app.data.levels)
            for index, region in enumerate(levels[:5]):
                p = app.progress = prepared_progress(app.data, region)
                app.states.reset(HarborState(app))
                boss_id = app.data.levels[region]['boss_id']
                # Prepared progress is explicit: the earned playthrough separately
                # verifies automatic popups after actual successful battles.
                Progression(app.data, p, app.saves.save).capture_boss(boss_id)
                popup = RegionUnlockedState(app, region, levels[index + 1])
                app.states.push(popup)
                assert not popup.content.max_offset
                assert all(app.ui.body.size(item.label)[0] <= rect.width - 12
                           for item, rect in zip(popup.menu.items, popup.menu.rects))
                capture(region + '-congratulations')
                click(popup.menu.rects[1])
                assert p.current_region == region
                assert levels[index + 1] in app.saves.load().unlocked_regions
                capture(region + '-stayed')
                app.states.push(RegionUnlockedState(app, region, levels[index + 1]))
                click(app.states.current.menu.rects[0])
                assert p.current_region == levels[index + 1]
                assert app.saves.load().current_region == levels[index + 1]
                assert p.discoveries[boss_id] == 1
                capture(region + '-proceeded')
                records.append({'region': region, 'stay_clicked': True, 'proceed_clicked': True,
                                'unlock_saved': True, 'destination': p.current_region})
            report = {'driver': pygame.display.get_driver(), 'prepared_progress': True, 'regions': records}
            (args.output / 'results.json').write_text(json.dumps(report, indent=2), encoding='utf-8')
            print(json.dumps(report, indent=2))
        finally:
            app.close()


if __name__ == '__main__':
    main()
