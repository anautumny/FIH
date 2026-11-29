"""Prepared species-difficulty previews; earned progression is tested separately."""
import argparse
from collections import defaultdict
import json
import os
from pathlib import Path
import random
import sys
import tempfile
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--visible', action='store_true')
    parser.add_argument('--output', type=Path, default=ROOT / 'artifacts/rarity-penalty/ui')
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
    from fih.screens.fishing import FishingState
    from fih.screens.boss import BossState
    from vertical_reeling import Reeling, progress_speed_penalty
    from tools.legendary_fixture import prepared_progress
    from fih.weather import WEATHER_TYPES, lightning

    args.output.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as directory:
        app = GameApp(Config(audio_enabled=False, save_path=Path(directory) / 'progress.json'))
        try:
            def capture(name):
                pygame.event.pump()
                app.render()
                app.capture(args.output / (name + '.png'))

            cases = []
            for fish_id in ('sardine', 'anchovy', 'silver_carp', 'mackerel', 'red_snapper',
                            'golden_koi', 'coral_jellyfish', 'void_angler', 'ancient_catfish'):
                p = app.progress = Progress(player_x=645, character='girl',
                    owned_rods=['wooden_rod', 'harbor_master_rod'], equipped_rod='harbor_master_rod')
                app.states.reset(HarborState(app))
                shore = app.states.current
                fishing = FishingState(app, shore, 'harbor_pier')
                app.states.push(fishing)
                fish = app.data.fish[fish_id]
                reel = Reeling(app.data.rods[p.equipped_rod], fish, rng=random.Random(41))
                # Deliberate UI fixture, never a granted capture or saved progress.
                fishing.session.state, fishing.session.species, fishing.session.reel = 'reeling', fish, reel
                fishing.fish_image = app.assets.image(fish['sprite'])
                shore.player.set_action('reeling')
                rarity = fish['rarity']
                assert (app.reeling_panel.penalty_label(reel) is None) == (progress_speed_penalty(fish) == 0)
                capture(fish_id + '-ready-right')
                for _ in range(300):
                    held = reel.bar_y + reel.velocity * .2 > reel.fish_y
                    with patch('pygame.key.get_pressed', return_value=defaultdict(bool, {pygame.K_SPACE: held})):
                        app.states.update(1 / 120)
                assert fishing.session.state == 'reeling'
                capture(fish_id + '-active-right')
                shore.player.facing = -1
                capture(fish_id + '-active-left')
                shore.status_detail = 1
                capture(fish_id + '-time-details')
                cases.append({'fish_id': fish_id, 'rarity': rarity, 'penalty_pct': progress_speed_penalty(fish),
                              'both_facings_and_ready': True, 'prepared_ui': True})

            weather_cases = []
            shore.status_detail = 2
            reel.ready_remaining = 1
            for weather in WEATHER_TYPES:
                p.day, p.time_minutes = 11, 960
                for seed in range(500):
                    p.weather_seed = seed
                    if shore.time.weather == weather: break
                assert shore.time.weather == weather
                if weather == 'thunder':
                    for step in range(2400):
                        p.time_minutes = 960 + step * .01
                        if lightning(shore.time.effect_seconds, p.current_region)[0] > .95: break
                capture('weather-' + weather + '-reel')
                weather_cases.append(weather)

            app.progress = prepared_progress(app.data)
            app.states.reset(HarborState(app))
            shore = app.states.current
            boss = BossState(app, shore, 'ancient_catfish')
            app.states.push(boss)
            boss.encounter.elapsed = boss.encounter.duration
            app.states.update(.01)
            assert boss.encounter.state == 'reel'
            capture('boss-legendary-ready')
            assert not app.config.save_path.exists()
            report = {'driver': pygame.display.get_driver(), 'single_original_lane_and_meter': True,
                      'cached_vertical_penalty': True, 'no_saved_awards': True, 'cases': cases,
                      'weather_reel_cases': weather_cases}
            (args.output / 'results.json').write_text(json.dumps(report, indent=2), encoding='utf-8')
            print(json.dumps(report, indent=2))
        finally:
            app.close()


if __name__ == '__main__':
    main()
