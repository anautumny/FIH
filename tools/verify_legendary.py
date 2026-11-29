"""Native UI verification with prepared saves, separate from earned playthroughs."""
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
    parser.add_argument('--output', type=Path, default=ROOT / 'artifacts/legendary-bites/ui')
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
    from fih.screens.boss import BossState
    from fih.screens.index import FishIndexState
    from fih.screens.economy import EconomyState
    from tools.legendary_fixture import prepared_progress
    from tools.fishing_pilot import shake_input
    args.output.mkdir(parents=True, exist_ok=True)
    captures = []
    with tempfile.TemporaryDirectory() as directory:
        app = GameApp(Config(save_path=Path(directory) / 'progress.json'))
        try:
            def press(key):
                app.handle_events([pygame.event.Event(pygame.KEYDOWN, key=key)])
            def capture(name):
                pygame.event.pump()
                app.render()
                app.capture(args.output / (name + '.png'))
                captures.append(name)
            for region in app.data.levels:
                p = app.progress = prepared_progress(app.data, region)
                boss = app.data.fish[app.data.levels[region]['boss_id']]
                bait_id = boss['preferred_bait']
                p.equipped_bait, p.bait_quantities = bait_id, {bait_id: 1}
                app.states.reset(AbyssState(app) if region == 'final_boss' else HarborState(app))
                shore = app.states.current
                zone = next(z for z in app.world.map['fishing_zones'] if z['id'] == boss['spot_id'])
                shore.player.x = p.player_x = (zone['x_min'] + zone['x_max']) / 2
                shore.camera = app.world.camera_for(shore.player.x)
                shore.notice_time = 0
                capture(region + '-waters')
                index = FishIndexState(app)
                index.selected = len(index.rows) - 1
                index.refresh_description()
                app.states.push(index)
                capture(region + '-bait-hint')
                index.description.scroll(100)
                capture(region + '-bite-chance')
                press(pygame.K_ESCAPE)
                bait = EconomyState(app, 'bait')
                bait.selected = next(i for i, row in enumerate(bait.rows) if row['id'] == bait_id)
                bait.refresh_description()
                app.states.push(bait)
                capture(region + '-bait-details')
                press(pygame.K_ESCAPE)
                press(pygame.K_f)
                fishing = app.states.current
                fishing.session.rng.seed(31)
                capture(region + '-casting')
                for _ in range(1000):
                    shake_input(app)
                    app.states.update(1 / 60)
                    if fishing.session.state == 'bite': break
                assert fishing.session.species['id'] == boss['id']
                capture(region + '-legendary-bite')
                assert app.saves.load().bait_quantities[bait_id] == 0
                press(pygame.K_SPACE)
                assert isinstance(app.states.current, BossState)
                capture(region + '-hooked-boss')
                press(pygame.K_q)
                assert app.states.current is shore
                if region == 'final_boss':
                    p.equipped_bait, p.bait_quantities = bait_id, {bait_id: 1}
                    press(pygame.K_f)
                    fishing = app.states.current
                    fishing.session.rng.seed(0)
                    for _ in range(1000):
                        shake_input(app)
                        app.states.update(1 / 60)
                        if fishing.session.empty: break
                    assert fishing.session.empty and p.bait_quantities[bait_id] == 1
                    for _ in range(50): app.states.update(1 / 60)
                    capture('abyss-empty-cast')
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
                      'all_six_cast_hook_paths': True, 'bait_consumption_saved': True,
                      'empty_cast_preserves_bait': True, 'captures': captures}
            (args.output / 'results.json').write_text(json.dumps(report, indent=2), encoding='utf-8')
            print(json.dumps(report, indent=2))
        finally:
            app.close()


if __name__ == '__main__':
    main()
