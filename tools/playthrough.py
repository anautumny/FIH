"""Scripted new-save playthrough using actual inputs, RNG, purchases and battles.

No gold, fish, completion flags or battle victories are granted. The pilot uses
the same input path as a player. All progress files are isolated in a temp folder.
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


def boss_input(encounter):
    """A test pilot: observe hazards and issue movement/Space inputs only."""
    from fih.bosses.encounter import WIDTH, HEIGHT
    if encounter.state == "reel":
        reel = encounter.reeling
        return (0, 0, reel.bar_y + reel.velocity * .2 > reel.fish_y)
    if encounter.state != "attack":
        return (0, 0, False)
    pattern = encounter.pattern
    x, y = encounter.x, encounter.y
    target = (WIDTH / 2, HEIGHT / 2)
    hazards = encounter.hazards()
    if pattern == "grid":
        safe = next(p for kind, p in hazards if kind == "safe")
        target = (safe[0] + safe[2] / 2, safe[1] + safe[3] / 2)
    elif pattern == "pulse":
        cx = hazards[0][1][0]
        target = (327 if cx <= WIDTH / 2 else 109, 54)
    elif pattern == "electric":
        return (0, 0, False) if hazards[0][0].endswith("stop") else (-1 if x > WIDTH / 2 else 1, 0, False)
    elif pattern == "charge":
        lane = int(hazards[0][1][1] / 36)
        target = (x, ((lane + 1) % 3) * 36 + 18)
    else:
        options = [(a, b) for a in (-1, 0, 1) for b in (-1, 0, 1)]
        def risk(option):
            mx, my = option
            score = 0
            for future in (.05, .15, .3):
                px = max(7, min(WIDTH - 7, x + mx * 105 * future))
                py = max(8, min(HEIGHT - 8, y + my * 105 * future))
                score += 1000 * encounter.is_dangerous(encounter.elapsed + future, px, py, bool(mx or my))
            return score + abs(x + mx * 10 - WIDTH / 2) * .01 + abs(y + my * 10 - HEIGHT / 2) * .01
        mx, my = min(options, key=risk)
        return mx, my, False
    return ((target[0] > x + 1) - (target[0] < x - 1),
            (target[1] > y + 1) - (target[1] < y - 1), False)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--visible", action="store_true")
    parser.add_argument("--output", type=Path, default=ROOT / "artifacts/playthrough")
    parser.add_argument("--seed", type=int, default=700)
    parser.add_argument("--final", action="store_true", help="Include the final boss and Victory")
    parser.add_argument("--character", choices=("boy", "girl"), default="boy")
    args = parser.parse_args()
    os.environ["PYGAME_HIDE_SUPPORT_PROMPT"] = "1"
    if not args.visible:
        os.environ["SDL_VIDEODRIVER"] = "dummy"
        os.environ["SDL_AUDIODRIVER"] = "dummy"
    import pygame
    from fih.app import GameApp
    from fih.core.config import Config
    from fih.screens.fishing import FishingState
    from fih.screens.boss import BossState
    from tests.helpers.legendary_encounter import fish_for_boss
    from tests.helpers.fishing_pilot import shake_input
    args.output.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as directory:
        app = GameApp(Config(save_path=Path(directory) / "progress.json"))
        captures, records = [], []
        try:
            keys = defaultdict(bool)
            def press(key): app.handle_events([pygame.event.Event(pygame.KEYDOWN, key=key)])
            def tick(dt=1 / 120):
                shake_input(app)
                app.states.update(dt)
            def capture(name):
                pygame.event.pump()
                app.render()
                app.capture(args.output / f"{name}.png")
                captures.append(name)
            with patch("pygame.key.get_pressed", return_value=keys):
                press(pygame.K_RETURN)
                if args.character == "girl": press(pygame.K_RIGHT)
                press(pygame.K_RETURN)
                total_casts = 0
                for region_index, region in enumerate(list(app.data.levels.values())[:5]):
                    if region_index:
                        press(pygame.K_m)
                        app.states.current.selected = region_index
                        press(pygame.K_RETURN)
                    harbor = app.states.current
                    assert app.progress.current_region == region["id"]
                    capture(region["id"] + "-village")
                    def walk(target):
                        keys.clear()
                        direction = 1 if target > harbor.player.x else -1
                        keys[pygame.K_d if direction > 0 else pygame.K_a] = True
                        for _ in range(1500):
                            if direction * (target - harbor.player.x) <= 0: break
                            tick(.1)
                        keys.clear()
                        tick(0)
                    def merchant(interaction):
                        npc = next(n for n in app.world.map["npcs"] if n["interaction"] == interaction)
                        walk(npc["x"])
                        press(pygame.K_e)
                        press(pygame.K_RETURN)
                    def sell():
                        merchant("sell_fish")
                        press(pygame.K_s)
                        press(pygame.K_RIGHT)
                        press(pygame.K_RETURN)
                        press(pygame.K_ESCAPE)
                        press(pygame.K_ESCAPE)
                    def buy(rod_id):
                        merchant("rod_shop")
                        screen = app.states.current
                        screen.selected = next(i for i, row in enumerate(screen.rows) if row["id"] == rod_id)
                        press(pygame.K_RETURN)
                        assert app.progress.equipped_rod == rod_id
                        press(pygame.K_ESCAPE)
                        press(pygame.K_ESCAPE)
                    local = app.data.regional_fish(region["id"])
                    regular = [f for f in local if f["kind"] == "regular"]
                    boss = app.data.fish[region["boss_id"]]
                    successes, casts = 0, 0
                    while not all(f["id"] in app.progress.discoveries for f in regular) or boss["required_rod_id"] not in app.progress.owned_rods:
                        if casts >= 200: raise AssertionError(f"Too many casts in {region['id']}")
                        for rod in app.data.rods.values():
                            if rod["level_id"] == region["id"] and rod["obtain"] == "shop" and rod["id"] not in app.progress.owned_rods and app.progress.gold >= rod["price_gold"]:
                                buy(rod["id"])
                        capacity = app.data.rods[app.progress.equipped_rod]["max_kg"]
                        eligible = [f for f in regular if f["weight_min_kg"] <= capacity]
                        missing = [f for f in eligible if f["id"] not in app.progress.discoveries]
                        target = missing[0] if missing else max(eligible, key=lambda f: f["min_sell_gold"])
                        if target["time"] != "any" and harbor.time.period != target["time"]: press(pygame.K_t)
                        zone = next(z for z in app.world.map["fishing_zones"] if z["id"] == target["spot_id"])
                        walk((zone["x_min"] + zone["x_max"]) / 2)
                        from tests.helpers.fishing_pilot import hold_rod
                        hold_rod(app)
                        press(pygame.K_f)
                        fishing = app.states.current
                        assert isinstance(fishing, FishingState)
                        fishing.session.rng.seed(args.seed + total_casts)
                        casts += 1
                        total_casts += 1
                        for step in range(12000):
                            if fishing.session.state == "bite": press(pygame.K_SPACE)
                            keys.clear()
                            if fishing.session.state == "reeling":
                                reel = fishing.session.reel
                                keys[pygame.K_SPACE] = reel.bar_y + reel.velocity * .2 > reel.fish_y
                            tick()
                            if step % 600 == 0: pygame.event.pump()
                            if fishing.session.state in ("caught", "escaped"): break
                        if fishing.session.state == "caught": successes += 1
                        if fishing.session.state=='escaped':
                            tick(.61)
                        else:
                            press(pygame.K_RETURN)
                        sell()
                    # A newly affordable rod may have been purchased at the last iteration.
                    if app.progress.equipped_rod != boss["required_rod_id"]:
                        merchant("rod_shop")
                        screen = app.states.current
                        screen.selected = next(i for i, row in enumerate(screen.rows) if row["id"] == boss["required_rod_id"])
                        press(pygame.K_RETURN)
                        press(pygame.K_ESCAPE)
                        press(pygame.K_ESCAPE)
                    if boss["time"] != "any" and harbor.time.period != boss["time"]: press(pygame.K_t)
                    zone = next(z for z in app.world.map["fishing_zones"] if z["id"] == boss["spot_id"])
                    walk((zone["x_min"] + zone["x_max"]) / 2)
                    capture(region["id"] + "-pier")
                    battle, boss_casts, extra_catches = fish_for_boss(app, boss['id'], keys,
                        seed=args.seed + total_casts,
                        capture=lambda name: capture(region['id'] + '-' + name))
                    total_casts += boss_casts
                    capture(region["id"] + "-boss")
                    retries = 0
                    for step in range(100000):
                        keys.clear()
                        mx, my, held = boss_input(battle.encounter)
                        keys[pygame.K_d], keys[pygame.K_a] = mx > 0, mx < 0
                        keys[pygame.K_s], keys[pygame.K_w] = my > 0, my < 0
                        keys[pygame.K_SPACE] = held
                        tick()
                        if step % 600 == 0: pygame.event.pump()
                        if battle.encounter.state == 'escaped':
                            retries += 1
                            if retries > 8: raise AssertionError(f"Boss recatches exceeded: {region['boss_id']}")
                            battle, more_casts, more_catches = fish_for_boss(app, boss['id'], keys,
                                seed=args.seed + total_casts)
                            boss_casts += more_casts
                            extra_catches += more_catches
                            total_casts += more_casts
                        if battle.encounter.state == "captured": break
                    assert battle.rewarded, region["boss_id"]
                    from fih.screens.capture import BossCaptureState
                    if isinstance(app.states.current, BossCaptureState):
                        app.states.update(2)
                    capture(region["id"] + "-captured")
                    if isinstance(app.states.current, BossCaptureState):
                        press(pygame.K_RETURN)
                    press(pygame.K_RETURN)
                    press(pygame.K_RETURN)
                    app.progress.validate(app.data)
                    record = {"region": region["id"], "casts": casts, "catches": successes,
                              "boss_fishing_casts": boss_casts, "boss_fishing_catches": extra_catches, "boss_recatches": retries}
                    records.append(record)
                    print(json.dumps(record), flush=True)
                assert len(app.saves.load().completed_regions) == 5
                if args.final:
                    press(pygame.K_m)
                    app.states.current.selected = 5
                    press(pygame.K_RETURN)
                    capture('abyss-fishing-shore')
                    battle, final_casts, _ = fish_for_boss(app, 'abyssal_serpent', keys,
                        seed=args.seed + total_casts, capture=lambda name: capture('abyss-' + name))
                    capture("abyss-phase-one")
                    # A real line break must return to fishing before another fight.
                    for step in range(60000):
                        keys.clear()
                        tick(1 / 30)
                        if step % 600 == 0: pygame.event.pump()
                        if battle.encounter.state == 'escaped': break
                    assert battle.encounter.state == 'escaped'
                    from fih.screens.abyss import AbyssState
                    assert isinstance(app.states.current, AbyssState)
                    capture('abyss-returned-to-fishing')
                    battle, more_casts, _ = fish_for_boss(app, 'abyssal_serpent', keys,
                        seed=args.seed + total_casts + final_casts,
                        capture=lambda name: capture('abyss-recatch-' + name))
                    final_casts += more_casts
                    final_recatches = 1
                    for step in range(100000):
                        keys.clear()
                        mx, my, held = boss_input(battle.encounter)
                        keys[pygame.K_d], keys[pygame.K_a] = mx > 0, mx < 0
                        keys[pygame.K_s], keys[pygame.K_w] = my > 0, my < 0
                        keys[pygame.K_SPACE] = held
                        tick()
                        if battle.encounter.phase == 2 and "abyss-phase-two" not in captures:
                            capture("abyss-phase-two")
                        if step % 600 == 0: pygame.event.pump()
                        if battle.encounter.state == 'escaped':
                            final_recatches += 1
                            assert final_recatches <= 8
                            battle, more_casts, _ = fish_for_boss(app, 'abyssal_serpent', keys,
                                seed=args.seed + total_casts + final_casts)
                            final_casts += more_casts
                        if battle.encounter.state == "captured": break
                    from fih.screens.capture import BossCaptureState
                    from fih.screens.ending import EndingState
                    if isinstance(app.states.current, BossCaptureState):
                        app.states.update(2)
                        capture('abyss-caught')
                        press(pygame.K_RETURN)
                    if isinstance(app.states.current, EndingState):
                        capture('ending-reflection')
                        press(pygame.K_ESCAPE)
                    from fih.screens.abyss import VictoryState
                    assert isinstance(app.states.current, VictoryState)
                    assert "leviathan_rod" in app.progress.owned_rods
                    assert all(f['id'] in app.progress.discoveries for f in app.data.indexed_fish)
                    capture("victory")
                permanent = dict(app.progress.discoveries)
                press(pygame.K_m)
                app.states.current.selected = 0
                press(pygame.K_RETURN)
                assert app.progress.current_region == "level_01"
                assert app.progress.discoveries == permanent
                capture("return-balaring")
                app.saves.save(app.progress)
                (args.output / "earned-progress.json").write_text(json.dumps(app.progress.to_dict(), indent=2), encoding="utf-8")
                report = {"driver": pygame.display.get_driver(), "regions": records, "captures": captures,
                          "character": args.character, "seed": args.seed,
                          "final_fishing_casts": final_casts if args.final else 0,
                          "final_recatches": final_recatches if args.final else 0,
                          "all_five_complete": True, "final_victory": args.final,
                          "revisit_preserves_progress": True, "manual_playtesting": False}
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
