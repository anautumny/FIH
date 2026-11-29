"""Prepared rod comparisons with actual mouse/keyboard shake inputs and hooks."""
import argparse
import json
import os
import random
from pathlib import Path
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--visible', action='store_true')
    parser.add_argument('--output', type=Path, default=ROOT / 'artifacts/shake/visuals')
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
    from fih.shake import ShakeSequence
    from tools.fishing_pilot import shake_input
    args.output.mkdir(parents=True, exist_ok=True)
    records, captures, measurements = [], [], []
    with tempfile.TemporaryDirectory() as directory:
        app = GameApp(Config(save_path=Path(directory) / 'progress.json'))
        try:
            def press(key):
                app.handle_events([pygame.event.Event(pygame.KEYDOWN, key=key),
                                   pygame.event.Event(pygame.KEYUP, key=key)])
            def capture(name):
                pygame.event.pump()
                app.render()
                app.capture(args.output / (name + '.png'))
                captures.append(name)
            comparisons = (('wooden_rod', None), ('wooden_rod', 'worm'), ('copper_rod', None),
                           ('harbor_master_rod', None), ('abyssal_rod', None))
            for rod, bait in comparisons:
                app.progress = Progress(player_x=645,
                    owned_rods=['wooden_rod', 'copper_rod', 'harbor_master_rod', 'abyssal_rod'],
                    equipped_rod=rod, equipped_bait=bait, bait_quantities={bait: 1} if bait else {})
                app.states.reset(HarborState(app))
                press(pygame.K_f)
                fishing = app.states.current
                fishing.session.rng.seed(2)
                fishing.session.shake = ShakeSequence(fishing.session.shake.required, random.Random(42))
                taps, targets = 0, []
                for frame in range(2000):
                    shake = fishing.session.shake
                    before = shake.hits
                    shake_input(app)
                    if shake.hits > before:
                        taps += 1
                        targets.append(round(shake.TARGET_TIME, 3))
                    app.states.update(1 / 60)
                    if fishing.session.state == 'bite': break
                assert fishing.session.state == 'bite'
                measurements.append({'rod': rod, 'bait': bait, 'perfect_taps': taps,
                    'cast_to_bite_seconds': round((frame + 1) / 60, 3), 'random_target_times': targets})
            durations = [case['cast_to_bite_seconds'] for case in measurements]
            assert durations[0] > durations[2] > durations[3] > durations[4]
            assert durations[1] < durations[0]
            for rod, bait in comparisons:
                prefix = rod + ('-worm' if bait else '')
                app.progress = Progress(player_x=645, owned_rods=['wooden_rod', 'copper_rod', 'harbor_master_rod', 'abyssal_rod'],
                                        equipped_rod=rod, equipped_bait=bait, bait_quantities={bait: 1} if bait else {})
                app.states.reset(HarborState(app))
                shore = app.states.current
                original_bait = dict(app.progress.bait_quantities)
                press(pygame.K_f)
                empty_cast = app.states.current
                before_rng = empty_cast.session.rng.getstate()
                press(pygame.K_f)
                app.states.update(.2)
                capture(prefix + '-empty-cast-pullback')
                app.states.update(.2)
                assert app.states.current is shore
                assert app.progress.bait_quantities == original_bait
                assert empty_cast.session.rng.getstate() == before_rng
                press(pygame.K_f)
                fishing = app.states.current
                fishing.session.rng.seed(2)
                app.states.update(.4)
                shake = fishing.session.shake
                capture(prefix + '-shake')
                before = shake.hits
                app.states.update(5)
                assert shake.hits == before and fishing.session.state == 'shaking'
                wrong = next(key for key in shake.KEYS if key != shake.letter)
                press(pygame.key.key_code(wrong))
                assert shake.hits == 0
                capture(prefix + '-wrong-key')
                app.states.update(shake.PROMPT_INTERVAL)
                press(pygame.key.key_code(shake.letter))
                assert shake.rating == 'Early' and shake.hits == .5
                capture(prefix + '-early')
                app.states.update(shake.PROMPT_INTERVAL)
                app.states.update(shake.TARGET_TIME - .15)
                press(pygame.key.key_code(shake.letter))
                assert shake.rating == 'Good' and shake.hits == 1.5
                capture(prefix + '-good')
                app.states.update(shake.PROMPT_INTERVAL)
                app.states.update(shake.TARGET_TIME)
                x, y, width, height = viewport(app.window.get_size())
                rect = fishing.shake_prompt_rect()
                pos = (x + rect.centerx * width // 480, y + rect.centery * height // 270)
                click = pygame.event.Event(pygame.MOUSEBUTTONDOWN, button=1, pos=pos)
                app.handle_events([click, click])
                assert shake.hits == min(3.5, shake.required) and shake.rating == 'Perfect!'
                capture(prefix + '-perfect-clicked')
                before = (shake.hits, shake.letter, shake.cooldown)
                press(pygame.K_F1)
                app.states.update(5)
                press(pygame.K_F1)
                assert (shake.hits, shake.letter, shake.cooldown) == before
                for _ in range(2000):
                    shake_input(app)
                    app.states.update(1 / 60)
                    if fishing.session.state == 'bite': break
                assert fishing.session.state == 'bite' and shake.hits == shake.required
                if bait: assert app.saves.load().bait_quantities[bait] == 0
                capture(prefix + '-bite')
                press(pygame.K_f)
                assert app.states.current is fishing and fishing.session.state == 'bite'
                press(pygame.K_SPACE)
                assert fishing.session.state == 'reeling' and fishing.session.reel.ready_remaining == 1
                capture(prefix + '-reel-ready')
                press(pygame.K_f)
                assert app.states.current is fishing and fishing.session.state == 'reeling'
                assert fishing.session.reel.ready_remaining == 1
                for _ in range(61): app.states.update(1 / 60)
                reel = fishing.session.reel
                assert reel.ready_remaining == 0 and reel.elapsed > 0
                before = (reel.progress, reel.bar_y, reel.fish_y, reel.elapsed)
                press(pygame.K_f)
                assert app.states.current is fishing and fishing.session.state == 'reeling'
                assert (reel.progress, reel.bar_y, reel.fish_y, reel.elapsed) == before
                assert not app.progress.inventory_fish
                capture(prefix + '-reel-f-ignored')
                if bait: assert app.progress.bait_quantities[bait] == 0
                records.append({'rod': rod, 'bait': bait, 'base_work': shake.required,
                                'mouse_and_keyboard': True, 'pause_preserved': True, 'bite_and_ready': True,
                                'timing_ratings': True, 'empty_cast_retrieval': True, 'bite_and_reel_ignore_f': True})
            for offset in range(0, len(captures), 6):
                group = captures[offset:offset + 6]
                sheet = pygame.Surface((960, ((len(group) + 1) // 2) * 290))
                sheet.fill((37, 39, 42))
                for index, name in enumerate(group):
                    x, y = index % 2 * 480, index // 2 * 290
                    sheet.blit(app.ui.small.render(name, False, (245, 230, 204)), (x + 6, y + 4))
                    sheet.blit(pygame.image.load(str(args.output / (name + '.png'))), (x, y + 20))
                pygame.image.save(sheet, str(args.output / f'contact-{offset // 6 + 1}.png'))
            report = {'driver': pygame.display.get_driver(), 'prepared_rods': True, 'cases': records,
                      'same_timing_seed_measurements': measurements}
            (args.output / 'results.json').write_text(json.dumps(report, indent=2), encoding='utf-8')
            print(json.dumps(report, indent=2))
        finally:
            app.close()


if __name__ == '__main__':
    main()
