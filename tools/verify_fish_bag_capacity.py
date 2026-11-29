"""Prepared 29-fish bag: catch the thirtieth, block casting, sell and cast again."""
import argparse
from collections import defaultdict
import copy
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
    parser.add_argument('--output', type=Path, default=ROOT / 'artifacts/fish-bag-capacity')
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
    from fih.screens.fishing import FishingState
    from fih.screens.economy import EconomyState
    from tools.fishing_pilot import shake_input

    args.output.mkdir(parents=True, exist_ok=True)
    captures = []
    with tempfile.TemporaryDirectory() as directory:
        app = GameApp(Config(save_path=Path(directory) / 'progress.json', audio_enabled=False))
        try:
            def press(key):
                app.handle_events([pygame.event.Event(pygame.KEYDOWN, key=key), pygame.event.Event(pygame.KEYUP, key=key)])

            def click(rect):
                x, y, w, h = viewport(app.window.get_size())
                app.handle_events([pygame.event.Event(pygame.MOUSEBUTTONDOWN, button=1,
                    pos=(x + rect.centerx * w // 480, y + rect.centery * h // 270))])

            def capture(name):
                pygame.event.pump()
                app.render()
                app.capture(args.output / (name + '.png'))
                captures.append(name)

            app.progress = Progress(player_x=645, discoveries={'sardine': 29},
                inventory_fish=[{'fish_id': 'sardine', 'weight_kg': .3} for _ in range(29)],
                equipped_bait='worm', bait_quantities={'worm': 3})
            app.states.reset(HarborState(app))
            shore = app.states.current
            click(shore.hotbar_slot_rect(1))
            capture('01-bag-29-of-30')
            press(pygame.K_i)
            from tools.fishing_pilot import hold_rod
            hold_rod(app)
            press(pygame.K_f)
            fishing = app.states.current
            assert isinstance(fishing, FishingState)
            fishing.session.rng.seed(2)
            keys = defaultdict(bool)
            with patch('pygame.key.get_pressed', return_value=keys):
                for _ in range(12000):
                    shake_input(app)
                    if fishing.session.state == 'bite': press(pygame.K_SPACE)
                    if fishing.session.state == 'reeling':
                        reel = fishing.session.reel
                        keys[pygame.K_SPACE] = reel.bar_y + reel.velocity * .2 > reel.fish_y
                    app.states.update(1 / 120)
                    if fishing.session.state in ('caught', 'escaped'): break
                assert fishing.session.state == 'caught'
                assert len(app.saves.load().inventory_fish) == 30
                app.states.update(1.1)
                capture('02-thirtieth-catch-saved')
                press(pygame.K_RETURN)
                before = copy.deepcopy(app.progress.to_dict())
                press(pygame.K_f)
                assert app.states.current is shore and app.progress.to_dict() == before
                capture('03-full-bag-blocks-casting')
                click(shore.inventory_rect)
                capture('04-full-bag-catches')
                press(pygame.K_BACKQUOTE)
                keys.clear()
                keys[pygame.K_a] = True
                while shore.player.x > 348: app.states.update(.05)
                keys.clear()
                press(pygame.K_e)
                press(pygame.K_RETURN)
                assert isinstance(app.states.current, EconomyState) and app.states.current.mode == 'sell'
                capture('05-full-bag-at-merchant')
                discoveries = dict(app.progress.discoveries)
                click(app.states.current.action_buttons()[0][0])
                assert len(app.saves.load().inventory_fish) == 29
                assert app.progress.discoveries == discoveries
                capture('06-one-fish-sold-space-freed')
                press(pygame.K_ESCAPE)
                press(pygame.K_ESCAPE)
                click(shore.inventory_rect)
                capture('07-bag-after-sale')
                press(pygame.K_BACKQUOTE)
                keys[pygame.K_d] = True
                while shore.player.x < 645: app.states.update(.05)
                keys.clear()
                press(pygame.K_f)
                assert isinstance(app.states.current, FishingState)
                capture('08-casting-resumes')
            report = {'driver': pygame.display.get_driver(), 'prepared_starting_fish': 29,
                'capacity': 30, 'thirtieth_catch_saved': True, 'full_bag_cast_blocked_without_mutation': True,
                'sale_saved_and_freed_space': True, 'index_preserved': True, 'casting_resumed': True, 'captures': captures}
            (args.output / 'results.json').write_text(json.dumps(report, indent=2), encoding='utf-8')
            print(json.dumps(report, indent=2))
        finally:
            app.close()


if __name__ == '__main__':
    main()
