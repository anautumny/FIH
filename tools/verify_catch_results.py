"""Native discovery/repeat-catch UI and the Balaring regular/legendary pier gate."""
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
    parser.add_argument('--output', type=Path, default=ROOT / 'artifacts/catch-results')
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
    from fih.screens.boss import BossState
    from tools.fishing_pilot import shake_input
    from tools.legendary_fixture import prepared_progress

    args.output.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as directory:
        app = GameApp(Config(audio_enabled=False, save_path=Path(directory) / 'progress.json'))
        try:
            def press(key):
                app.handle_events([pygame.event.Event(pygame.KEYDOWN, key=key),
                                   pygame.event.Event(pygame.KEYUP, key=key)])

            def capture(name):
                pygame.event.pump()
                app.render()
                app.capture(args.output / (name + '.png'))

            def bite(seed):
                press(pygame.K_f)
                fishing = app.states.current
                fishing.session.rng.seed(seed)
                for _ in range(2000):
                    shake_input(app)
                    app.states.update(1 / 60)
                    if fishing.session.state == 'bite': break
                assert fishing.session.state == 'bite'
                return fishing

            def catch():
                fishing = bite(2)
                press(pygame.K_SPACE)
                for _ in range(10000):
                    reel = fishing.session.reel
                    held = reel.bar_y + reel.velocity * .2 > reel.fish_y
                    with patch('pygame.key.get_pressed', return_value=defaultdict(bool, {pygame.K_SPACE: held})):
                        app.states.update(1 / 120)
                    if fishing.session.state in ('caught', 'escaped'): break
                assert fishing.session.state == 'caught'
                return fishing

            app.progress = Progress(player_x=645)
            app.states.reset(HarborState(app))
            shore = app.states.current
            first = catch()
            assert first.session.new_discovery
            capture('01-new-fish-pull-and-text-summary')
            app.states.update(1.1)
            assert app.states.current is first
            capture('02-compact-new-bestiary-popup')
            x, y, width, height = viewport(app.window.get_size())
            rect = first.discovery_menu.rects[0]
            pos = (x + rect.centerx * width // 480, y + rect.centery * height // 270)
            app.handle_events([pygame.event.Event(pygame.MOUSEBUTTONDOWN, button=1, pos=pos)])
            assert app.states.current is shore
            repeated = catch()
            assert not repeated.session.new_discovery
            capture('03-repeat-pull-summary')
            app.states.update(1.1)
            assert app.states.current is shore and len(app.states.stack) == 1
            assert len(app.saves.load().inventory_fish) == 2
            capture('04-repeat-summary-without-popup')
            chance = repeated.session.catch_probability
            app.states.update(7.1)
            assert shore.catch_summary_time == 0
            capture('05-summary-expired')

            p = app.progress = prepared_progress(app.data)
            p.player_x, p.equipped_bait, p.bait_quantities = 641.5, 'worm', {'worm': 42}
            app.states.reset(HarborState(app))
            shore = app.states.current
            shore.notice_time = 0
            capture('06-right-gear-at-regular-pier-guidance')
            regular = bite(31)
            assert regular.session.species['kind'] == 'regular'
            assert not regular.session.rules.boss_ready('ancient_catfish', 'harbor_pier', shore.time.period)
            p.player_x = 734
            app.states.reset(HarborState(app))
            shore = app.states.current
            shore.notice_time = 0
            capture('07-moved-to-rightmost-legendary-pier')
            boss = bite(31)
            assert boss.session.species['id'] == 'ancient_catfish'
            assert boss.session.catch_probability > 0
            capture('08-ancient-catfish-legendary-bite')
            press(pygame.K_SPACE)
            assert isinstance(app.states.current, BossState)
            assert app.states.current.catch_probability == boss.session.catch_probability
            capture('09-boss-hooked-through-fishing')
            report = {'driver': pygame.display.get_driver(), 'compact_discovery_popup': True,
                      'repeat_returns_to_shore_without_popup': True, 'both_catches_saved_once': True,
                      'repeat_bite_probability': chance, 'summary_expiry': True,
                      'boss_blocked_at_regular_pier': True, 'boss_hooks_at_legendary_pier': True,
                      'legendary_bite_probability': boss.session.catch_probability, 'temporary_saves': True}
            (args.output / 'results.json').write_text(json.dumps(report, indent=2), encoding='utf-8')
            print(json.dumps(report, indent=2))
        finally:
            app.close()


if __name__ == '__main__':
    main()
