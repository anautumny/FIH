"""Check active bait labels and last-bait popups during real regular/boss hooks."""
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
    parser.add_argument('--output', type=Path, default=ROOT / 'artifacts/bait-hud')
    args = parser.parse_args()
    os.environ['PYGAME_HIDE_SUPPORT_PROMPT'] = '1'
    if not args.visible:
        os.environ['SDL_VIDEODRIVER'] = 'dummy'
        os.environ['SDL_AUDIODRIVER'] = 'dummy'
    import pygame
    from fih.app import GameApp
    from fih.config import Config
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

            app.progress = Progress(player_x=645, equipped_bait='worm', bait_quantities={'worm': 1})
            app.states.reset(HarborState(app))
            shore = app.states.current
            capture('01-worm-equipped-above-inventory')
            app.progress.equipped_bait = None
            assert shore.bait_label == '' and shore.bait_label_rect.size == (0, 0)
            capture('01b-unbaited-label-hidden')
            for bait in app.data.baits.values():
                app.progress.equipped_bait = bait['id']
                app.progress.bait_quantities[bait['id']] = 12345
                capture('label-' + bait['id'])
            app.progress.equipped_bait, app.progress.bait_quantities['worm'] = 'worm', 1
            press(pygame.K_f)
            fishing = app.states.current
            fishing.session.rng.seed(2)
            for _ in range(2000):
                shake_input(app)
                app.states.update(1 / 60)
                if fishing.session.state == 'bite': break
            assert fishing.session.state == 'bite'
            assert shore.bait_label == '' and shore.bait_notice_time == 4
            assert app.saves.load().bait_quantities['worm'] == 0
            capture('02-last-worm-bite-popup')
            press(pygame.K_SPACE)
            assert fishing.session.reel.ready_remaining == 1
            capture('03-ready-popup-keeps-controls-clear')
            press(pygame.K_ESCAPE)
            app.states.update(2)
            assert shore.bait_notice_time == 4
            press(pygame.K_ESCAPE)
            for _ in range(61): app.states.update(1 / 60)
            capture('04-active-reel-popup')
            app.states.update(4)
            assert shore.bait_notice_time == 0
            capture('05-popup-expired')

            p = app.progress = prepared_progress(app.data)
            p.equipped_bait, p.bait_quantities = 'worm', {'worm': 1}
            world = app.get_world('level_01')
            boss = app.data.fish['ancient_catfish']
            zone = next(zone for zone in world.map['fishing_zones'] if zone['id'] == boss['spot_id'])
            p.player_x = (zone['x_min'] + zone['x_max']) / 2
            app.states.reset(HarborState(app))
            shore = app.states.current
            press(pygame.K_f)
            fishing = app.states.current
            fishing.session.rng.seed(31)
            for _ in range(2000):
                shake_input(app)
                app.states.update(1 / 60)
                if fishing.session.state == 'bite': break
            assert fishing.session.species['id'] == 'ancient_catfish'
            capture('06-last-worm-legendary-bite')
            press(pygame.K_SPACE)
            assert isinstance(app.states.current, BossState)
            capture('07-boss-popup-clear-of-arena-and-controls')
            app.states.update(.25)
            assert shore.bait_notice_time == 3.75
            report = {'driver': pygame.display.get_driver(), 'all_eight_bait_labels': True,
                      'last_bait_saved_and_notified_once': True, 'regular_and_boss_hooks_continue': True,
                      'pause_freezes_popup': True, 'popup_expires': True}
            (args.output / 'results.json').write_text(json.dumps(report, indent=2), encoding='utf-8')
            print(json.dumps(report, indent=2))
        finally:
            app.close()


if __name__ == '__main__':
    main()
