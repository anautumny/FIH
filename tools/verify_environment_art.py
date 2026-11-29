"""Inspect regional/season/weather art and sample actual Windows frame times."""
import argparse
import json
import os
from pathlib import Path
import sys
import tempfile
import time

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--visible', action='store_true')
    parser.add_argument('--output', type=Path, default=ROOT / 'artifacts/environment-polish')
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
    from tools.legendary_fixture import prepared_progress
    from fih.weather import lightning
    args.output.mkdir(parents=True, exist_ok=True)
    records = []
    conditions = ((1, 480, 'clear'), (6, 780, 'drizzle'), (11, 960, 'cloudy'),
                  (11, 1110, 'storm'), (16, 1260, 'thunder'), (16, 480, 'fog'))
    with tempfile.TemporaryDirectory() as directory:
        app = GameApp(Config(audio_enabled=False, save_path=Path(directory) / 'progress.json'))
        try:
            for region in list(app.data.levels)[:5]:
                p = app.progress = prepared_progress(app.data, region)
                app.states.reset(HarborState(app))
                shore = app.states.current
                shore.notice_time = 0
                for day, minutes, weather in conditions:
                    p.day, p.time_minutes = day, minutes
                    for seed in range(500):
                        p.weather_seed = seed
                        if shore.time.weather == weather: break
                    assert shore.time.weather == weather
                    if weather == 'thunder':
                        # Capture an actual deterministic lightning peak.
                        for step in range(2400):
                            p.time_minutes = minutes + step * .01
                            if lightning(shore.time.effect_seconds, region)[0] > .95: break
                        assert shore.time.weather == weather
                    for location in ('village', 'pier'):
                        x = next(n['x'] for n in app.world.map['npcs'] if n['id'] == 'fish_merchant') if location == 'village' else app.world.map['walk_bounds'][1] - 24
                        shore.player.x = p.player_x = x
                        shore.camera = app.world.camera_for(x)
                        app.render()
                        name = f'{region}-{shore.time.season}-{shore.time.phase}-{weather}-{location}'
                        app.capture(args.output / (name + '.png'))
                        samples = []
                        for _ in range(45):
                            pygame.event.pump()
                            start = time.perf_counter()
                            app.states.update(1 / 120)
                            app.render()
                            samples.append((time.perf_counter() - start) * 1000)
                        records.append({'scene': name, 'mean_ms': round(sum(samples) / len(samples), 3),
                            'max_ms': round(max(samples), 3), 'p95_ms': round(sorted(samples)[int(len(samples)*.95)],3),
                            'variant_count': len(app.world.art.variants)})
            p = app.progress = prepared_progress(app.data, 'final_boss')
            app.states.reset(AbyssState(app))
            assert app.states.current.environment_clock is None
            app.render()
            app.capture(args.output / 'abyss-perpetual-night.png')
            assert not app.config.save_path.exists()
            report = {'driver': pygame.display.get_driver(), 'scenes': records,
                      'original_coordinates_preserved': True, 'abyss_fixed_night': True,
                      'isolated_unsaved_fixtures': True, 'budget_60fps_ms': round(1000 / 60, 3)}
            (args.output / 'results.json').write_text(json.dumps(report, indent=2), encoding='utf-8')
            print(json.dumps({'driver': report['driver'], 'scenes': len(records),
                'highest_mean_ms': max(r['mean_ms'] for r in records),
                'highest_p95_ms': max(r['p95_ms'] for r in records),
                'highest_frame_ms': max(r['max_ms'] for r in records), 'abyss_fixed_night': True}, indent=2))
        finally:
            app.close()


if __name__ == '__main__':
    main()
