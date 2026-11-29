"""Walk both characters past every fish stall with isolated prepared progress."""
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
    parser.add_argument('--output', type=Path, default=ROOT / 'artifacts/merchant-visibility')
    args = parser.parse_args()
    os.environ['PYGAME_HIDE_SUPPORT_PROMPT'] = '1'
    if not args.visible:
        os.environ['SDL_VIDEODRIVER'] = 'dummy'
        os.environ['SDL_AUDIODRIVER'] = 'dummy'
    import pygame
    from fih.app import GameApp
    from fih.config import Config
    from fih.screens.dialogue import DialogueState
    from fih.screens.economy import EconomyState
    from fih.screens.harbor import HarborState
    from tools.legendary_fixture import prepared_progress

    args.output.mkdir(parents=True, exist_ok=True)
    cases = []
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

            for region in list(app.data.levels)[:-1]:
                merchant = next(npc for npc in app.get_world(region).map['npcs'] if npc['id'] == 'fish_merchant')
                for character in ('boy', 'girl'):
                    p = app.progress = prepared_progress(app.data, region)
                    p.character, p.player_x = character, merchant['x'] - 52
                    app.states.reset(HarborState(app))
                    shore = app.states.current
                    shore.notice_time = 0
                    for direction in (1, -1):
                        targets = (merchant['x'] - 24, merchant['x'], merchant['x'] + 24)
                        if direction < 0: targets = targets[::-1]
                        for index, target in enumerate(targets):
                            for _ in range(100):
                                if direction * (target - shore.player.x) <= 0: break
                                held = defaultdict(bool, {pygame.K_d if direction > 0 else pygame.K_a: True})
                                with patch('pygame.key.get_pressed', return_value=held):
                                    app.states.update(1 / 60)
                            else:
                                raise AssertionError('Walk did not reach merchant')
                            capture(f'{region}-{character}-{direction}-{index}')
                        if direction > 0:
                            # Start the return traversal just beyond the counter.
                            shore.player.x += 28
                    shore.player.stop()
                    assert shore.using_rod and shore.player.held_rod_id == p.equipped_rod
                    press(pygame.K_e)
                    assert isinstance(app.states.current, DialogueState)
                    press(pygame.K_RETURN)
                    assert isinstance(app.states.current, EconomyState)
                    assert app.states.current.mode == 'sell'
                    press(pygame.K_ESCAPE)
                    press(pygame.K_ESCAPE)
                    assert app.states.current is shore
                    cases.append({'region': region, 'character': character,
                                  'walk_both_directions': True, 'held_rod': True,
                                  'merchant_and_sell_menu': True})
            sheet = pygame.Surface((960, 5 * 290))
            sheet.fill((37, 39, 42))
            for i, case in enumerate(cases):
                name = f"{case['region']}-{case['character']}"
                x, y = i % 2 * 480, i // 2 * 290
                sheet.blit(app.ui.small.render(name, False, (245, 230, 204)), (x + 6, y + 3))
                sheet.blit(pygame.image.load(str(args.output / (name + '-1-1.png'))), (x, y + 20))
            pygame.image.save(sheet, str(args.output / 'merchant-contact.png'))
            report = {'driver': pygame.display.get_driver(), 'cases': cases, 'temporary_saves': True}
            (args.output / 'results.json').write_text(json.dumps(report, indent=2), encoding='utf-8')
            print(json.dumps(report, indent=2))
        finally:
            app.close()


if __name__ == '__main__':
    main()
