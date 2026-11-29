"""Prepared owned items; native input checks for Bag, HUD details and casting."""
import argparse
import json
import os
from pathlib import Path
import sys
import tempfile
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--visible', action='store_true')
    parser.add_argument('--output', type=Path, default=ROOT / 'artifacts/bag-hud/verification')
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
    from fih.screens.overlays import PauseState
    from tools.fishing_pilot import shake_input
    args.output.mkdir(parents=True, exist_ok=True)
    captures = []
    with tempfile.TemporaryDirectory() as directory:
        app = GameApp(Config(save_path=Path(directory) / 'progress.json'))
        try:
            def press(key):
                app.handle_events([pygame.event.Event(pygame.KEYDOWN, key=key),
                                   pygame.event.Event(pygame.KEYUP, key=key)])
            def physical(rect):
                x, y, width, height = viewport(app.window.get_size())
                return x + rect.centerx * width // 480, y + rect.centery * height // 270
            def click(rect):
                app.handle_events([pygame.event.Event(pygame.MOUSEBUTTONDOWN, button=1, pos=physical(rect))])
            def capture(name, hover=None):
                with patch('pygame.mouse.get_pos', return_value=physical(hover) if hover else (0, 0)):
                    app.render()
                app.capture(args.output / (name + '.png'))
                captures.append(name)
            app.progress = Progress(player_x=645, gold=164, day=2, time_minutes=354,
                owned_rods=['wooden_rod', 'copper_rod'], bait_quantities={'worm': 3, 'shrimp': 2},
                inventory_fish=[{'fish_id': 'sardine', 'weight_kg': .3}])
            app.states.reset(HarborState(app))
            shore = app.states.current
            capture('01-new-hud')
            capture('02-clock-hover', shore.TIME_ICON_RECT)
            capture('03-weather-hover', shore.WEATHER_ICON_RECT)
            capture('03b-spring-season-hover', shore.SEASON_ICON_RECT)
            old_day, old_minutes = app.progress.day, app.progress.time_minutes
            app.progress.day, app.progress.time_minutes = 5, 1439
            capture('03c-season-about-to-change', shore.SEASON_ICON_RECT)
            shore.time.advance(1.25)
            assert shore.time.season == 'summer'
            capture('03d-summer-season-hover', shore.SEASON_ICON_RECT)
            click(shore.SEASON_ICON_RECT)
            assert shore.status_detail == 3
            click(shore.SEASON_ICON_RECT)
            assert shore.status_detail == 0
            app.progress.day, app.progress.time_minutes = old_day, old_minutes
            click(shore.MENU_RECT)
            assert isinstance(app.states.current, PauseState)
            capture('04-center-menu')
            press(pygame.K_ESCAPE)
            click(shore.hotbar_slot_rect(1))
            bag = app.states.current
            capture('05-bag-rods')
            assert 'Put away' not in [item[1] for item in bag.action_buttons()]
            press(pygame.K_i)
            press(pygame.K_1)
            assert app.progress.equipped_rod == 'wooden_rod' and not shore.using_rod
            capture('06-rod-stowed-with-one')
            press(pygame.K_f)
            assert app.states.current is shore
            capture('07-casting-blocked')
            press(pygame.K_i)
            bag = app.states.current
            press(pygame.K_DOWN)
            press(pygame.K_RETURN)
            assert app.progress.equipped_rod == 'copper_rod'
            capture('08-copper-equipped')
            click(bag.tab_rects[1])
            press(pygame.K_DOWN)
            press(pygame.K_RETURN)
            assert app.progress.equipped_bait == 'shrimp'
            capture('09-owned-bait-equipped')
            press(pygame.K_i)
            press(pygame.K_BACKQUOTE)
            capture('10-bag-catches')
            press(pygame.K_BACKQUOTE)
            loaded = app.saves.load()
            assert (loaded.equipped_rod, loaded.equipped_bait) == ('copper_rod', 'shrimp')
            from tools.fishing_pilot import hold_rod
            hold_rod(app)
            press(pygame.K_f)
            fishing = app.states.current
            assert fishing.session.rod['id'] == 'copper_rod' and fishing.session.bait['id'] == 'shrimp'
            app.states.update(.4)
            capture('11-shake-without-counter')
            press(pygame.K_h)
            capture('12-clock-during-shake')
            press(pygame.K_h)
            press(pygame.K_h)
            capture('12b-season-during-shake')
            press(pygame.K_h)
            for _ in range(2000):
                shake_input(app)
                app.states.update(1 / 60)
                if fishing.session.state == 'bite': break
            assert fishing.session.state == 'bite'
            press(pygame.K_SPACE)
            capture('13-equipped-copper-reel')
            assert app.saves.load().bait_quantities['shrimp'] == 1
            for offset in range(0, len(captures), 6):
                group = captures[offset:offset + 6]
                sheet = pygame.Surface((960, ((len(group) + 1) // 2) * 290))
                sheet.fill((37, 39, 42))
                for index, name in enumerate(group):
                    x, y = index % 2 * 480, index // 2 * 290
                    sheet.blit(app.ui.small.render(name, False, (245, 230, 204)), (x + 6, y + 4))
                    sheet.blit(pygame.image.load(str(args.output / (name + '.png'))), (x, y + 20))
                pygame.image.save(sheet, str(args.output / f'contact-{offset // 6 + 1}.png'))
            report = {'driver': pygame.display.get_driver(), 'prepared_owned_items': True,
                      'bag_equipment_saved_and_used': True, 'stowed_rod_cast_blocked': True,
                      'put_away_button_removed': True,
                      'hover_and_key_details': True, 'shake_counter_hidden': True, 'captures': captures}
            report['season_icon_and_rollover'] = True
            (args.output / 'results.json').write_text(json.dumps(report, indent=2), encoding='utf-8')
            print(json.dumps(report, indent=2))
        finally:
            app.close()


if __name__ == '__main__':
    main()
