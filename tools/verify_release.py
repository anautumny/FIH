"""Resume earned progress, review final menus and measure native update/render.

The optional progress source is copied into a temporary save. Benchmarks exclude
frame limiting and are measurements on this machine, not a hardware guarantee.
"""
import argparse
from collections import defaultdict
import json
import os
from pathlib import Path
import statistics
import sys
import tempfile
import time
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--visible", action="store_true")
    parser.add_argument("--progress", type=Path, default=ROOT / "artifacts/phase8-girl/earned-progress.json")
    parser.add_argument("--output", type=Path, default=ROOT / "artifacts/release")
    parser.add_argument("--samples", type=int, default=300)
    args = parser.parse_args()
    if args.samples < 1: parser.error("--samples must be positive")
    os.environ["PYGAME_HIDE_SUPPORT_PROMPT"] = "1"
    if not args.visible:
        os.environ["SDL_VIDEODRIVER"] = "dummy"
        os.environ["SDL_AUDIODRIVER"] = "dummy"
    import pygame
    from fih.app import GameApp
    from fih.config import Config, viewport
    from fih.screens.abyss import AbyssState, VictoryState
    from fih.screens.main_menu import MainMenuState
    args.output.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as directory:
        save_path = Path(directory) / "progress.json"
        save_path.write_bytes(args.progress.read_bytes())
        app = GameApp(Config(save_path=save_path))
        captures, benchmarks = [], []
        try:
            def press(key): app.handle_events([pygame.event.Event(pygame.KEYDOWN, key=key)])
            def capture(name):
                pygame.event.pump()
                app.render()
                app.capture(args.output / f"{name}.png")
                captures.append(name)
            pygame.event.clear()
            capture("main-menu")
            press(pygame.K_RETURN)
            assert all(f['id'] in app.progress.discoveries for f in app.data.indexed_fish)
            assert app.progress.owned_rods.count("leviathan_rod") == 1
            press(pygame.K_i)
            press(pygame.K_END)
            capture("leviathan-inventory")
            press(pygame.K_RETURN)
            assert app.progress.equipped_rod == "leviathan_rod"
            press(pygame.K_i)
            press(pygame.K_b)
            press(pygame.K_END)
            capture("complete-index")
            press(pygame.K_b)
            press(pygame.K_m)
            capture("all-regions-unlocked")
            app.states.current.selected = 5
            press(pygame.K_RETURN)
            assert isinstance(app.states.current, AbyssState)
            capture('completed-abyss-replay-shore')
            app.states.reset(MainMenuState(app))
            press(pygame.K_RETURN)
            assert isinstance(app.states.current, VictoryState)
            capture("resumed-victory")
            assert app.progress.owned_rods.count("leviathan_rod") == 1
            app.states.current.main_menu()
            app.states.current.menu.selected = next(i for i, item in enumerate(app.states.current.menu.items) if item.label == 'Sound')
            press(pygame.K_RETURN)
            press(pygame.K_SPACE)
            capture("sound-muted")
            press(pygame.K_SPACE)
            press(pygame.K_ESCAPE)
            app.states.current.menu.selected = next(i for i, item in enumerate(app.states.current.menu.items) if item.label == 'Controls')
            press(pygame.K_RETURN)
            for page in range(3):
                capture(f"controls-{page + 1}")
                press(pygame.K_TAB)
            press(pygame.K_ESCAPE)
            app.states.current.menu.selected = 0
            press(pygame.K_RETURN)
            assert isinstance(app.states.current, VictoryState)
            press(pygame.K_m)
            app.states.current.selected = 0
            press(pygame.K_RETURN)
            app.handle_events([pygame.event.Event(pygame.VIDEORESIZE, w=1700, h=1000)])
            capture("letterboxed")
            assert viewport(app.window.get_size()) == (130, 95, 1440, 810)
            pygame.image.save(app.window, str(args.output / "letterboxed-window.png"))
            app.handle_events([pygame.event.Event(pygame.VIDEORESIZE, w=480, h=270)])
            capture("native-resolution")
            app.handle_events([pygame.event.Event(pygame.VIDEORESIZE, w=1440, h=810)])
            for region in list(app.data.levels)[:5]:
                app.travel(region)
                keys = defaultdict(bool, {pygame.K_d: True})
                with patch("pygame.key.get_pressed", return_value=keys):
                    for _ in range(20):
                        app.states.update(1 / 60)
                        app.render()
                    durations = []
                    for _ in range(args.samples):
                        pygame.event.pump()
                        start = time.perf_counter()
                        app.states.update(1 / 60)
                        app.render()
                        durations.append((time.perf_counter() - start) * 1000)
                values = sorted(durations)
                benchmarks.append({"region": region, "samples": len(values),
                                   "mean_ms": round(statistics.mean(values), 3),
                                   "median_ms": round(statistics.median(values), 3),
                                   "p95_ms": round(values[int(.95 * (len(values) - 1))], 3),
                                   "max_ms": round(max(values), 3), "budget_60fps_ms": round(1000 / 60, 3)})
            app.travel("level_01")
            harbor = app.states.current
            harbor.player.x = app.progress.player_x = 645
            harbor.camera = app.world.camera_for(645)
            harbor.player.facing = -1
            keys = defaultdict(bool)
            with patch("pygame.key.get_pressed", return_value=keys):
                press(pygame.K_f)
                fishing = app.states.current
                fishing.session.rng.seed(991)
                capture("casting-left")
                for _ in range(2000):
                    from tools.fishing_pilot import shake_input
                    shake_input(app)
                    app.states.update(1 / 120)
                    if fishing.session.state == "bite": break
                press(pygame.K_SPACE)
                capture("vertical-reeling-left")
                rect = fishing.panel.draw(app.canvas, fishing.session.reel, fishing.fish_image,
                                          harbor.player.screen_rect(harbor.camera), -1)
                assert not rect.colliderect(harbor.player.screen_rect(harbor.camera))
                press(pygame.K_ESCAPE)
                capture("fishing-paused")
                press(pygame.K_ESCAPE)
                durations = []
                for _ in range(300):
                    reel = fishing.session.reel
                    keys[pygame.K_SPACE] = reel.bar_y + reel.velocity * .2 > reel.fish_y
                    pygame.event.pump()
                    start = time.perf_counter()
                    app.states.update(1 / 120)
                    app.render()
                    durations.append((time.perf_counter() - start) * 1000)
                values = sorted(durations)
                benchmarks.append({"stage": "vertical_reeling", "samples": len(values),
                                   "mean_ms": round(statistics.mean(values), 3),
                                   "median_ms": round(statistics.median(values), 3),
                                   "p95_ms": round(values[int(.95 * (len(values) - 1))], 3),
                                   "max_ms": round(max(values), 3), "budget_60fps_ms": round(1000 / 60, 3)})
                for _ in range(5000):
                    reel = fishing.session.reel
                    keys[pygame.K_SPACE] = reel.bar_y + reel.velocity * .2 > reel.fish_y
                    app.states.update(1 / 120)
                    if fishing.session.state in ("caught", "escaped"): break
                assert fishing.session.state == "caught"
                capture("success-pose-left")
                for _ in range(135): app.states.update(1 / 120)
                capture("caught-left")
                press(pygame.K_RETURN)
                capture("hotbar-captured-fish")
            assert app.save_progress()
            assert all(f['id'] in app.saves.load().discoveries for f in app.data.indexed_fish)
            report = {"driver": pygame.display.get_driver(), "window": app.window.get_size(),
                      "canvas": app.canvas.get_size(), "resumed_species": len(app.data.indexed_fish),
                      "one_time_reward_verified": True, "benchmarks": benchmarks,
                      "captures": captures, "manual_playtesting": False}
            (args.output / "results.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
            for start in range(0, len(captures), 6):
                group = captures[start:start + 6]
                sheet = pygame.Surface((960, ((len(group) + 1) // 2) * 290))
                sheet.fill((37, 39, 42))
                for index, name in enumerate(group):
                    x, y = index % 2 * 480, index // 2 * 290
                    sheet.blit(app.ui.small.render(name, False, (245, 230, 204)), (x + 6, y + 4))
                    sheet.blit(pygame.image.load(str(args.output / f"{name}.png")), (x, y + 20))
                pygame.image.save(sheet, str(args.output / f"contact-{start // 6 + 1}.png"))
            print(json.dumps(report, indent=2))
        finally:
            app.close()


if __name__ == "__main__": main()
