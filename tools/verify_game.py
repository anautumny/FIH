"""Scripted actual-game checks and screen captures, always using temporary saves."""
from collections import defaultdict
import argparse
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
    parser.add_argument("--visible", action="store_true")
    parser.add_argument("--output", type=Path, default=ROOT / "artifacts/game")
    args = parser.parse_args()
    os.environ["PYGAME_HIDE_SUPPORT_PROMPT"] = "1"
    if not args.visible:
        os.environ["SDL_VIDEODRIVER"] = "dummy"
        os.environ["SDL_AUDIODRIVER"] = "dummy"
    import pygame
    from fih.app import GameApp
    from fih.config import Config
    from fih.save import Progress
    from fih.screens.harbor import HarborState
    args.output.mkdir(parents=True, exist_ok=True)
    captures = []
    with tempfile.TemporaryDirectory() as directory:
        app = GameApp(Config(save_path=Path(directory) / "progress.json"))
        try:
            def press(key):
                app.handle_events([pygame.event.Event(pygame.KEYDOWN, key=key)])

            def tick(held=False, dt=1 / 120):
                from tools.fishing_pilot import shake_input
                shake_input(app)
                with patch("pygame.key.get_pressed", return_value=defaultdict(bool, {pygame.K_SPACE: held})):
                    app.states.update(dt)

            def capture(name):
                pygame.event.pump()
                app.render()
                app.capture(args.output / f"{name}.png")
                captures.append(name)

            app.progress = Progress(player_x=645)
            app.states.replace(HarborState(app))
            press(pygame.K_f)
            fishing = app.states.current
            fishing.session.rng.seed(2)
            capture("casting")
            for _ in range(2000):
                tick()
                if fishing.session.state == "shaking" and "shake-mode" not in captures:
                    capture("shake-mode")
                if fishing.session.state == "bite": break
            capture("bite")
            press(pygame.K_SPACE)
            capture('reel-get-ready')
            before = (fishing.session.reel.fish_y, fishing.session.reel.bar_y, fishing.session.reel.progress)
            for _ in range(60): tick(held=True)
            assert (fishing.session.reel.fish_y, fishing.session.reel.bar_y, fishing.session.reel.progress) == before
            for _ in range(62): tick()
            capture("vertical-reeling")
            for _ in range(5000):
                reel = fishing.session.reel
                tick(reel.bar_y + reel.velocity * .2 > reel.fish_y)
                if fishing.session.state in ("caught", "escaped"): break
            assert fishing.session.state == "caught"
            capture("success-animation")
            for _ in range(45): tick()
            capture("fish-pulled-from-water")
            for _ in range(90): tick()
            capture("fish-caught")
            press(pygame.K_RETURN)
            press(pygame.K_f)
            fishing = app.states.current
            for _ in range(2000):
                tick()
                if fishing.session.state == "escaped": break
            assert fishing.session.state == "escaped"
            capture("failed-animation")
            for _ in range(80): tick()
            capture("fish-escaped")
            press(pygame.K_RETURN)
            press(pygame.K_t)
            capture("night")
            assert len(app.saves.load().inventory_fish) == 1
            # Earn the rod price through real catches and sales, with no gold grant.
            from fishing_rules import sale_value
            goal = app.data.rods['copper_rod']['price_gold'] + app.data.baits['worm']['price_gold']
            for _ in range(30-len(app.progress.inventory_fish)):
                proceeds = sum(sale_value(app.data.fish[c['fish_id']],c['weight_kg']) for c in app.progress.inventory_fish)
                if app.progress.gold + proceeds >= goal: break
                press(pygame.K_f)
                fishing = app.states.current
                fishing.session.rng.seed(2)
                for _ in range(2000):
                    tick()
                    if fishing.session.state == "bite": break
                press(pygame.K_SPACE)
                for _ in range(5000):
                    reel = fishing.session.reel
                    tick(reel.bar_y + reel.velocity * .2 > reel.fish_y)
                    if fishing.session.state in ("caught", "escaped"): break
                assert fishing.session.state == "caught"
                press(pygame.K_RETURN)
            harbor = app.states.current
            harbor.player.x = 348
            press(pygame.K_e)
            press(pygame.K_RETURN)
            capture("fish-merchant")
            press(pygame.K_s)
            press(pygame.K_RIGHT)
            press(pygame.K_RETURN)
            assert app.progress.gold >= goal and not app.progress.inventory_fish
            capture("fish-sold")
            press(pygame.K_ESCAPE)
            press(pygame.K_ESCAPE)
            harbor.player.x = 204
            press(pygame.K_e)
            press(pygame.K_RETURN)
            press(pygame.K_DOWN)
            press(pygame.K_RETURN)
            assert app.progress.equipped_rod == "copper_rod"
            capture("rod-purchased")
            press(pygame.K_ESCAPE)
            press(pygame.K_RIGHT)
            press(pygame.K_RETURN)
            press(pygame.K_RETURN)
            press(pygame.K_SPACE)
            assert app.progress.equipped_bait == "worm"
            capture("bait-shop")
            press(pygame.K_ESCAPE)
            press(pygame.K_ESCAPE)
            press(pygame.K_i)
            capture("inventory")
            press(pygame.K_ESCAPE)
            for offset in range(0, len(captures), 6):
                group = captures[offset:offset + 6]
                sheet = pygame.Surface((960, ((len(group) + 1) // 2) * 290))
                sheet.fill((37, 39, 42))
                for index, name in enumerate(group):
                    x, y = index % 2 * 480, index // 2 * 290
                    sheet.blit(app.ui.small.render(name, False, (245, 230, 204)), (x + 6, y + 4))
                    sheet.blit(pygame.image.load(str(args.output / f"{name}.png")), (x, y + 20))
                pygame.image.save(sheet, str(args.output / f"contact-{offset // 6 + 1}.png"))
            print(json.dumps({"driver": pygame.display.get_driver(), "captures": captures,
                              "capture_and_escape_verified": True, "manual_playtesting": False}, indent=2))
        finally:
            app.close()


if __name__ == "__main__":
    main()
