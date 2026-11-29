"""Verify regional bait stock, purchases and equipment with temporary saves."""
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
    parser.add_argument('--output', type=Path, default=ROOT / 'artifacts/bait-shop-stock')
    args = parser.parse_args()
    os.environ['PYGAME_HIDE_SUPPORT_PROMPT'] = '1'
    if not args.visible:
        os.environ['SDL_VIDEODRIVER'] = 'dummy'
        os.environ['SDL_AUDIODRIVER'] = 'dummy'
    import pygame
    from fih.app import GameApp
    from fih.config import Config, viewport
    from fih.screens.harbor import HarborState
    from fih.screens.economy import EconomyState
    from tools.legendary_fixture import prepared_progress

    args.output.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as directory:
        app = GameApp(Config(audio_enabled=False, save_path=Path(directory) / 'progress.json'))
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

            stock = list(app.data.baits)
            for region, count in zip(list(app.data.levels)[:-1], (6, 9, 11, 13, 14)):
                p = app.progress = prepared_progress(app.data, region)
                p.gold = 1266
                app.states.reset(HarborState(app))
                shop = EconomyState(app, 'bait')
                app.states.push(shop)
                assert [row['id'] for row in shop.rows] == stock[:count]
                assert all(not row.get('locked') for row in shop.rows)
                capture(region + '-available-stock-first')
                press(pygame.K_END)
                capture(region + '-available-stock-last')
                if region == 'level_01':
                    assert shop.rows[shop.selected]['id'] == 'minnow'
                    assert not p.bait_quantities and not app.config.save_path.exists()
                elif region == 'level_04':
                    assert shop.action_buttons()[2][-1]
                    capture('03-mystic-bait-available')
                    click(shop.action_buttons()[2][0])
                    assert p.gold == 666 and p.bait_quantities['mystic_bait'] == 5
                    click(shop.action_buttons()[1][0])
                    saved = app.saves.load()
                    assert saved.equipped_bait == 'mystic_bait' and saved.bait_quantities['mystic_bait'] == 5
                    capture('04-purchased-and-equipped')
                    p.gold, shop.notice = 119, ''
                    assert 'Need 120 G' in shop.footer_text()
                    click(shop.action_buttons()[0][0])
                    assert shop.notice == 'Need 120 G for 1 Mystic Bait; you have 119 G.'
                    capture('05-insufficient-gold-explained')
            # Existing equipment survives visiting a shop that cannot sell it.
            p.current_region = 'level_01'
            p.bait_quantities['mystic_bait'] = 3
            p.equipped_bait = 'mystic_bait'
            app.states.reset(HarborState(app))
            shop = EconomyState(app, 'bait')
            app.states.push(shop)
            assert [row['id'] for row in shop.rows] == stock[:6]
            assert p.bait_quantities['mystic_bait'] == 3 and p.equipped_bait == 'mystic_bait'
            capture('06-returned-to-first-island-stock')
            report = {'driver': pygame.display.get_driver(), 'all_five_shops_hide_locked_bait': True,
                      'level_four_buy_five_and_equip_saved': True, 'specific_gold_and_level_messages': True}
            (args.output / 'results.json').write_text(json.dumps(report, indent=2), encoding='utf-8')
            print(json.dumps(report, indent=2))
        finally:
            app.close()


if __name__ == '__main__':
    main()
