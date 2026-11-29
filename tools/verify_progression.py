"""Complete Balaring with actual catches, transactions and boss input.

Scripted feedback input is used; no fish discoveries, gold or boss victories are
granted directly. Temporary saves are isolated from the player's adventure.
"""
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
    parser.add_argument("--visible", action="store_true")
    parser.add_argument("--output", type=Path, default=ROOT / "artifacts/progression")
    args = parser.parse_args()
    os.environ["PYGAME_HIDE_SUPPORT_PROMPT"] = "1"
    if not args.visible:
        os.environ["SDL_VIDEODRIVER"] = "dummy"
        os.environ["SDL_AUDIODRIVER"] = "dummy"
    import pygame
    from fih.app import GameApp
    from fih.config import Config
    from fih.screens.fishing import FishingState
    from fih.screens.boss import BossState
    args.output.mkdir(parents=True, exist_ok=True)
    captures = []
    with tempfile.TemporaryDirectory() as directory:
        app = GameApp(Config(save_path=Path(directory) / "progress.json"))
        try:
            keys = defaultdict(bool)
            def press(key): app.handle_events([pygame.event.Event(pygame.KEYDOWN, key=key)])
            def tick(dt=1 / 60):
                from tools.fishing_pilot import shake_input
                shake_input(app)
                app.states.update(dt)
            def capture(name):
                pygame.event.pump()
                app.render()
                app.capture(args.output / f"{name}.png")
                captures.append(name)
            with patch("pygame.key.get_pressed", return_value=keys):
                press(pygame.K_RETURN)
                press(pygame.K_RETURN)
                harbor = app.states.current
                def walk(target):
                    keys.clear()
                    direction = 1 if target > harbor.player.x else -1
                    keys[pygame.K_d if direction > 0 else pygame.K_a] = True
                    for _ in range(1500):
                        if direction * (target - harbor.player.x) <= 0: break
                        tick(.1)
                    keys.clear()
                    tick(0)
                def sell():
                    walk(348)
                    press(pygame.K_e)
                    press(pygame.K_RETURN)
                    press(pygame.K_s)
                    press(pygame.K_RIGHT)
                    press(pygame.K_RETURN)
                    press(pygame.K_ESCAPE)
                    press(pygame.K_ESCAPE)
                def buy(rod_id):
                    walk(204)
                    press(pygame.K_e)
                    press(pygame.K_RETURN)
                    screen = app.states.current
                    screen.selected = next(i for i, row in enumerate(screen.rows) if row["id"] == rod_id)
                    press(pygame.K_RETURN)
                    assert app.progress.equipped_rod == rod_id
                    press(pygame.K_ESCAPE)
                    press(pygame.K_ESCAPE)
                press(pygame.K_b)
                capture("index-undiscovered")
                press(pygame.K_b)
                catches = 0
                attempts = 0
                regular = {f["id"] for f in app.data.regional_fish("level_01") if f["kind"] == "regular"}
                while not regular.issubset(app.progress.discoveries) or "harbor_master_rod" not in app.progress.owned_rods:
                    if attempts > 150: raise AssertionError("Balaring did not complete within 150 casts")
                    for rod_id in ("copper_rod", "harbor_master_rod"):
                        if rod_id not in app.progress.owned_rods and app.progress.gold >= app.data.rods[rod_id]["price_gold"]:
                            buy(rod_id)
                    walk(645)
                    press(pygame.K_f)
                    fishing = app.states.current
                    assert isinstance(fishing, FishingState)
                    fishing.session.rng.seed(100 + attempts)
                    attempts += 1
                    for step in range(10000):
                        if fishing.session.state == "bite": press(pygame.K_SPACE)
                        keys.clear()
                        if fishing.session.state == "reeling":
                            reel = fishing.session.reel
                            keys[pygame.K_SPACE] = reel.bar_y + reel.velocity * .2 > reel.fish_y
                        tick(1 / 120)
                        if step % 300 == 0: pygame.event.pump()
                        if fishing.session.state in ("caught", "escaped"): break
                    if fishing.session.state == "caught": catches += 1
                    press(pygame.K_RETURN)
                    sell()
                press(pygame.K_b)
                capture("index-five-regular")
                press(pygame.K_b)
                walk(732)
                from tools.legendary_encounter import fish_for_boss
                battle, boss_casts, _ = fish_for_boss(app, 'ancient_catfish', keys, capture=capture)
                capture("ancient-catfish-attack")
                # A real failed encounter must return to the shore for a new cast.
                for _ in range(60000):
                    keys.clear()
                    tick(1 / 30)
                    state = battle.encounter.state
                    if state == 'escaped': break
                assert battle.encounter.state == 'escaped'
                assert app.states.current is harbor
                capture('returned-to-fishing')
                battle, more_casts, _ = fish_for_boss(app, 'ancient_catfish', keys, seed=131)
                boss_casts += more_casts
                for step in range(60000):
                    keys.clear()
                    e = battle.encounter
                    if e.state == "attack": keys[pygame.K_d] = e.x < 428
                    elif e.state == "reel":
                        if "boss-vertical-reel" not in captures: capture("boss-vertical-reel")
                        keys[pygame.K_SPACE] = e.reeling.bar_y + e.reeling.velocity * .2 > e.reeling.fish_y
                    tick(1 / 120)
                    if step % 600 == 0: pygame.event.pump()
                    if e.state in ('captured', 'escaped'): break
                assert battle.encounter.state == "captured", battle.encounter.state
                assert battle.rewarded
                capture("catfish-captured")
                capture("new-island-unlocked")
                press(pygame.K_RETURN)
                press(pygame.K_b)
                capture("index-complete")
                press(pygame.K_b)
                press(pygame.K_m)
                capture("banago-unlocked")
                loaded = app.saves.load()
                assert loaded.completed_regions == ["level_01"]
                assert loaded.unlocked_regions == ["level_01", "level_02"]
                assert "ancient_catfish" in loaded.captured_bosses
                report = {"driver": pygame.display.get_driver(), "casts": attempts, "catches": catches,
                          "boss_fishing_casts": boss_casts,
                          "completed": loaded.completed_regions, "unlocked": loaded.unlocked_regions,
                          "loss_returns_to_fishing": True, "new_island_popup": True,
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
