"""Native four-season UI, discovery-gated details and actual nonpreferred catch."""
import argparse
from collections import defaultdict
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
    parser.add_argument('--output', type=Path, default=ROOT / 'artifacts/season-preferences/ui')
    args = parser.parse_args()
    os.environ['PYGAME_HIDE_SUPPORT_PROMPT'] = '1'
    if not args.visible:
        os.environ['SDL_VIDEODRIVER'] = 'dummy'
        os.environ['SDL_AUDIODRIVER'] = 'dummy'
    import pygame
    from fishing_rules import preference_multiplier
    from fih.app import GameApp
    from fih.config import Config, viewport
    from fih.economy import Economy
    from fih.save import Progress
    from fih.screens.harbor import HarborState
    from fih.screens.economy import EconomyState
    from tools.fishing_pilot import shake_input, hold_rod

    args.output.mkdir(parents=True, exist_ok=True)
    captures = []
    with tempfile.TemporaryDirectory() as directory:
        app = GameApp(Config(save_path=Path(directory) / 'progress.json', audio_enabled=False))
        try:
            def press(key):
                app.handle_events([pygame.event.Event(pygame.KEYDOWN, key=key), pygame.event.Event(pygame.KEYUP, key=key)])

            def capture(name, hover=None):
                x, y, w, h = viewport(app.window.get_size())
                pos = (x + hover.centerx * w // 480, y + hover.centery * h // 270) if hover else (0, 0)
                with patch('pygame.mouse.get_pos', return_value=pos): app.render()
                app.capture(args.output / (name + '.png'))
                captures.append(name)

            keys = defaultdict(bool)

            def land(name):
                hold_rod(app)
                press(pygame.K_f)
                fishing = app.states.current
                fishing.session.rng.seed(2)
                for _ in range(12000):
                    shake_input(app)
                    if fishing.session.state == 'bite': press(pygame.K_SPACE)
                    if fishing.session.state == 'reeling':
                        reel = fishing.session.reel
                        keys[pygame.K_SPACE] = reel.bar_y + reel.velocity * .2 > reel.fish_y
                    app.states.update(1 / 120)
                    if fishing.session.state in ('caught', 'escaped'): break
                keys.clear()
                assert fishing.session.state == 'caught'
                fish_id = fishing.session.species['id']
                app.states.update(1.1)
                capture(name)
                press(pygame.K_RETURN)
                return fish_id

            app.progress = Progress(player_x=645, weather_seed=123, equipped_bait='worm', bait_quantities={'worm': 2})
            app.states.reset(HarborState(app))
            shore, p = app.states.current, app.progress
            for day, season in ((1, 'spring'), (6, 'summer'), (11, 'autumn'), (16, 'winter')):
                p.day = day
                assert shore.time.season == season
                capture('01-season-' + season, shore.SEASON_ICON_RECT)
            p.day, p.time_minutes = 5, 1439
            capture('02-five-day-boundary-before', shore.SEASON_ICON_RECT)
            shore.time.advance(1.25)
            assert (p.day, shore.time.season) == (6, 'summer')
            capture('03-five-day-boundary-after', shore.SEASON_ICON_RECT)
            p.day, p.time_minutes = 1, 480
            press(pygame.K_3)
            index = app.states.current
            assert all(row['description'].startswith('Clue\n') for row in index.rows)
            assert all('Preferred' not in row['description'] and 'kg' not in row['description'] for row in index.rows)
            capture('04-uncaught-only-clue')
            press(pygame.K_END)
            capture('05-uncaught-legendary-only-clue')
            press(pygame.K_3)
            app.states.push(EconomyState(app, 'bait'))
            assert not any('Attracts:' in row['description'] for row in app.states.current.rows)
            capture('06-bait-shop-no-spoilers')
            press(pygame.K_ESCAPE)
            with patch('pygame.key.get_pressed', return_value=keys):
                fish_id = land('07-first-real-catch')
                press(pygame.K_3)
                index = app.states.current
                index.selected = next(i for i, row in enumerate(index.rows) if row['id'] == fish_id)
                index.refresh_description()
                assert 'Preferred season:' in index.rows[index.selected]['description']
                capture('08-discovered-details-revealed')
                index.description.scroll(3)
                capture('09-discovered-season-time-weather')
                press(pygame.K_3)
                Economy(app.data, p, app.saves.save).sell()
                assert p.discoveries[fish_id] == 1 and not p.inventory_fish
                p.day, p.time_minutes, p.equipped_bait = 16, 1200, None
                for seed in range(100):
                    p.weather_seed = seed
                    if shore.time.weather == 'fog': break
                assert shore.time.weather == 'fog'
                capture('10-nonpreferred-conditions', shore.SEASON_ICON_RECT)
                off_id = land('11-caught-with-no-preferences-matching')
                off_fish = app.data.fish[off_id]
                assert preference_multiplier(off_fish, None, 'night', 'winter', 'fog') == 1
                assert len(app.saves.load().inventory_fish) == 1
            bonus = preference_multiplier(app.data.fish['sardine'], app.data.baits['worm'], 'day', 'spring', 'clear')
            assert bonus == 13.5
            report = {'driver': pygame.display.get_driver(), 'all_four_season_icons': True,
                'five_day_rollover': True, 'uncaught_details_hidden': True, 'bait_shop_no_spoilers': True,
                'actual_catch_reveals_details': fish_id, 'selling_preserves_details': True,
                'actual_nonpreferred_catch': off_id, 'all_preferences_weight_multiplier': bonus, 'captures': captures}
            (args.output / 'results.json').write_text(json.dumps(report, indent=2), encoding='utf-8')
            print(json.dumps(report, indent=2))
        finally:
            app.close()


if __name__ == '__main__':
    main()
