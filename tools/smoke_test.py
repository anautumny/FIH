"""Render the Phase 1 flow using an isolated save and capture reviewable screens.

Run: python tools/smoke_test.py [--visible] [--output artifacts/phase1]
This is scripted integration/render verification, not manual gameplay testing.
"""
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
    parser.add_argument("--visible", action="store_true")
    parser.add_argument("--output", type=Path, default=ROOT / "artifacts/phase1")
    args = parser.parse_args()
    if not args.visible:
        os.environ["SDL_VIDEODRIVER"] = "dummy"
        os.environ["SDL_AUDIODRIVER"] = "dummy"
    os.environ["PYGAME_HIDE_SUPPORT_PROMPT"] = "1"
    import pygame
    from fih.app import GameApp
    from fih.config import Config
    from fih.screens.character import CharacterSelectState
    from fih.screens.main_menu import MainMenuState
    from fih.screens.overlays import CreditsState

    args.output.mkdir(parents=True, exist_ok=True)
    screenshots = []
    with tempfile.TemporaryDirectory() as folder:
        app = GameApp(Config(save_path=Path(folder) / "progress.json"))
        try:
            def press(key):
                app.handle_events([pygame.event.Event(pygame.KEYDOWN, key=key)])

            def capture(name):
                app.render()
                app.capture(args.output / f"{name}.png")
                screenshots.append(name)

            capture("01-main-menu")
            press(pygame.K_RETURN)
            capture("02-character-boy")
            press(pygame.K_RIGHT)
            capture("03-character-girl")
            press(pygame.K_RETURN)
            capture("04-harbor-village")
            app.states.current.player.x = 645
            app.progress.player_x = 645
            app.states.current.camera = app.world.camera_for(645)
            app.states.current.notice_time = 0
            capture("05-harbor-pier")
            press(pygame.K_ESCAPE)
            capture("06-pause")
            press(pygame.K_ESCAPE)
            press(pygame.K_m)
            press(pygame.K_RIGHT)
            press(pygame.K_RETURN)
            capture("07-locked-sea-chart")
            press(pygame.K_ESCAPE)
            harbor = app.states.current
            harbor.player.x = 48
            harbor.camera = 0
            harbor.notice_time = 0
            press(pygame.K_e)
            capture("08-guide-dialogue")
            press(pygame.K_ESCAPE)
            press(pygame.K_ESCAPE)
            press(pygame.K_DOWN)
            press(pygame.K_RETURN)
            capture("09-controls")
            press(pygame.K_ESCAPE)
            press(pygame.K_DOWN)
            press(pygame.K_RETURN)
            assert isinstance(app.states.current, MainMenuState)
            capture("10-continue-available")
            press(pygame.K_DOWN)
            press(pygame.K_RETURN)
            capture("11-new-adventure-confirm")
            press(pygame.K_ESCAPE)
            app.states.push(CreditsState(app))
            capture("12-credits")
            press(pygame.K_END)
            capture("13-credits-end")

            # Verify the actual clock-driven loop, with the same application.
            pygame.event.clear()
            frames = app.run(max_frames=60)
            assert frames == 60
            assert app.saves.load().character == "girl"
            for start in range(0, len(screenshots), 6):
                group = screenshots[start:start + 6]
                sheet = pygame.Surface((960, 3 * 290))
                sheet.fill((37, 39, 42))
                for index, name in enumerate(group):
                    x, y = index % 2 * 480, index // 2 * 290
                    sheet.blit(app.ui.small.render(name, False, (245, 230, 204)), (x + 8, y + 4))
                    sheet.blit(pygame.image.load(str(args.output / f"{name}.png")), (x, y + 20))
                pygame.image.save(sheet, str(args.output / f"contact-{start // 6 + 1}.png"))
            report = {"video_driver": pygame.display.get_driver(),
                      "window_size": app.window.get_size(), "internal_size": app.canvas.get_size(),
                      "audio_initialized": bool(pygame.mixer.get_init()),
                      "clock_driven_frames": frames, "screens": screenshots,
                      "save_roundtrip": True, "manual_playtesting": False}
            (args.output / "smoke-results.json").write_text(json.dumps(report, indent=2) + "\n")
            print(json.dumps(report, indent=2))
        finally:
            app.close()


if __name__ == "__main__":
    main()
