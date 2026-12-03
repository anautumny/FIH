"""Single integrated FIH entry point. Run with Python and Pygame installed."""
import argparse
import os
from pathlib import Path


def main():
    parser = argparse.ArgumentParser(description="FIH — Fish, Index, Hunt")
    parser.add_argument("--scale", type=int, choices=(1, 2, 3, 4), default=3)
    parser.add_argument("--no-audio", action="store_true", help="Run silently")
    parser.add_argument("--headless", action="store_true", help="Use SDL dummy drivers for automated checks")
    parser.add_argument("--frames", type=int, help="Exit after N frames (for smoke checks)")
    parser.add_argument("--screenshot", type=Path, help="Save the final 480x270 rendered canvas")
    parser.add_argument("--save", type=Path, help="Override the JSON save path")
    args = parser.parse_args()
    if args.frames is not None and args.frames <= 0:
        parser.error("--frames must be positive")
    os.environ.setdefault("PYGAME_HIDE_SUPPORT_PROMPT", "1")
    if args.headless:
        os.environ["SDL_VIDEODRIVER"] = "dummy"
        os.environ["SDL_AUDIODRIVER"] = "dummy"
    try:
        from fih.app import GameApp
        from fih.core.assets import AssetError
        from fih.core.config import Config, INTERNAL_SIZE
    except ModuleNotFoundError as exc:
        if exc.name != "pygame":
            raise
        raise SystemExit("Pygame is required. Run: python -m pip install -r requirements.txt") from exc
    config = Config(window_size=tuple(size * args.scale for size in INTERNAL_SIZE),
                    save_path=args.save.resolve() if args.save else Config().save_path,
                    audio_enabled=not args.no_audio)
    app = None
    try:
        app = GameApp(config)
        app.run(max_frames=args.frames, screenshot=args.screenshot)
    except (AssetError, OSError) as exc:
        raise SystemExit(str(exc)) from exc
    finally:
        if app:
            app.close()
        else:
            import pygame
            from fih.ui.components import set_image_loader
            set_image_loader()
            pygame.quit()


if __name__ == "__main__":
    main()
