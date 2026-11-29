"""Exercise Phase 2 in Pygame using scripted held keys and isolated saves.

Run: python tools/verify_world.py [--visible] [--output artifacts/phase2]
Captures both characters, all walk frames, bounds, NPC dialogue and pause.
Scripted input and rendered-screen inspection do not replace human playtesting.
"""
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
    parser.add_argument("--output", type=Path, default=ROOT / "artifacts/phase2")
    args = parser.parse_args()
    os.environ["PYGAME_HIDE_SUPPORT_PROMPT"] = "1"
    if not args.visible:
        os.environ["SDL_VIDEODRIVER"] = "dummy"
        os.environ["SDL_AUDIODRIVER"] = "dummy"
    import pygame
    from fih.app import GameApp
    from fih.config import Config
    from fih.screens.dialogue import DialogueState
    from fih.screens.harbor import HarborState

    args.output.mkdir(parents=True, exist_ok=True)
    reports = []
    with tempfile.TemporaryDirectory() as directory:
        for character in ("boy", "girl"):
            app = GameApp(Config(save_path=Path(directory) / f"{character}.json"))
            captures = []
            try:
                def press(key):
                    app.handle_events([pygame.event.Event(pygame.KEYDOWN, key=key)])

                def capture(name):
                    app.render()
                    app.capture(args.output / f"{character}-{name}.png")
                    captures.append(name)

                def advance(direction, dt):
                    held = defaultdict(bool, {pygame.K_d if direction > 0 else pygame.K_a: True})
                    with patch("pygame.key.get_pressed", return_value=held):
                        app.states.update(dt)

                def walk_to(target):
                    direction = 1 if target > harbor.player.x else -1
                    for tick in range(1200):
                        if direction * (target - harbor.player.x) <= 0:
                            break
                        advance(direction, 1 / 60)
                        if tick % 30 == 0:
                            pygame.event.pump()
                            app.render()
                    else:
                        raise AssertionError(f"Could not walk to {target}")
                    harbor.player.stop()

                pygame.event.clear()
                press(pygame.K_RETURN)
                if character == "girl":
                    press(pygame.K_RIGHT)
                capture("selection")
                press(pygame.K_RETURN)
                harbor = app.states.current
                assert isinstance(harbor, HarborState)
                assert app.progress.character == character
                harbor.notice_time = 0
                capture("idle")
                harbor.player.elapsed = 1.9
                capture("blink")
                assert harbor.player.frame_index == 1
                for direction, name in ((1, "right"), (-1, "left")):
                    for frame in range(4):
                        advance(direction, 0.125)
                        assert harbor.player.frame_index == (frame + 1) % 4
                        capture(f"walk-{name}-{frame}")
                walk_to(754)
                assert harbor.player.x == 754 and harbor.camera == 480
                capture("right-bound")
                for npc_id, target in (("fish_merchant", 348), ("rod_merchant", 204), ("harbor_guide", 48)):
                    walk_to(target)
                    press(pygame.K_e)
                    assert isinstance(app.states.current, DialogueState)
                    frozen = (harbor.player.x, harbor.elapsed, harbor.player.elapsed)
                    advance(1, 0.5)
                    assert (harbor.player.x, harbor.elapsed, harbor.player.elapsed) == frozen
                    capture(f"dialogue-{npc_id}")
                    press(pygame.K_ESCAPE)
                walk_to(12)
                assert harbor.player.x == 12 and harbor.camera == 0
                capture("left-bound")
                advance(1, 0.1)
                press(pygame.K_ESCAPE)
                assert harbor.player.pose == "idle"
                frozen = (harbor.player.x, harbor.elapsed)
                advance(1, 1)
                assert (harbor.player.x, harbor.elapsed) == frozen
                capture("pause")
                saved_x = harbor.player.x
                app.states.current.to_menu()
                press(pygame.K_RETURN)
                assert app.progress.character == character
                assert app.states.current.player.x == saved_x
                capture("continued")
                pygame.event.clear()
                held = defaultdict(bool, {pygame.K_d: True})
                with patch("pygame.key.get_pressed", return_value=held):
                    frames = app.run(max_frames=30)
                assert frames == 30
                assert app.saves.load().player_x > saved_x
                capture("clock-driven-walk")

                def contact(names, output):
                    sheet = pygame.Surface((960, 290 * 3))
                    sheet.fill((37, 39, 42))
                    for index, name in enumerate(names):
                        x, y = index % 2 * 480, index // 2 * 290
                        sheet.blit(app.ui.small.render(f"{character}: {name}", False, (245, 230, 204)), (x + 8, y + 4))
                        sheet.blit(pygame.image.load(str(args.output / f"{character}-{name}.png")), (x, y + 20))
                    pygame.image.save(sheet, str(args.output / output))

                contact(["selection", "walk-right-1", "walk-left-2", "right-bound",
                         "left-bound", "pause"], f"{character}-world-contact.png")
                contact(["dialogue-harbor_guide", "dialogue-rod_merchant", "dialogue-fish_merchant",
                         "blink", "continued", "clock-driven-walk"], f"{character}-dialogue-contact.png")
                reports.append({"character": character, "video_driver": pygame.display.get_driver(),
                                "window": app.window.get_size(), "canvas": app.canvas.get_size(),
                                "clock_driven_walk_frames": frames, "bounds_verified": True,
                                "npc_dialogue_freezes_world": True, "save_continue_verified": True,
                                "captures": captures})
            finally:
                app.close()
    result = {"characters": reports, "scripted_input": True, "manual_playtesting": False}
    (args.output / "world-results.json").write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
