"""Native UI review of the dedicated menu, equipment hotbar and expanded catches."""
import argparse
from collections import defaultdict
import copy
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
    parser.add_argument('--visible', action='store_true')
    parser.add_argument('--output', type=Path, default=ROOT / 'artifacts/equipment-inventory')
    args = parser.parse_args()
    os.environ['PYGAME_HIDE_SUPPORT_PROMPT'] = '1'
    if not args.visible:
        os.environ['SDL_VIDEODRIVER'] = 'dummy'
        os.environ['SDL_AUDIODRIVER'] = 'dummy'
    import pygame
    from fih.app import GameApp
    from fih.config import Config, viewport
    from fih.screens.harbor import HarborState
    from fih.screens.bag import BagState
    from fih.screens.index import FishIndexState
    from fih.screens.fish_inventory import FishInventoryState
    from fih.screens.fishing import FishingState
    from fih.screens.main_menu import MainMenuState
    from tools.fishing_pilot import shake_input

    args.output.mkdir(parents=True, exist_ok=True)
    captures = []
    with tempfile.TemporaryDirectory() as directory:
        app = GameApp(Config(save_path=Path(directory) / 'progress.json', audio_enabled=False))
        try:
            def press(key):
                app.handle_events([pygame.event.Event(pygame.KEYDOWN, key=key), pygame.event.Event(pygame.KEYUP, key=key)])

            def click(rect):
                x, y, w, h = viewport(app.window.get_size())
                app.handle_events([pygame.event.Event(pygame.MOUSEBUTTONDOWN, button=1,
                    pos=(x + rect.centerx * w // 480, y + rect.centery * h // 270))])

            def capture(name):
                pygame.event.pump()
                app.render()
                app.capture(args.output / (name + '.png'))
                captures.append(name)

            capture('01-dedicated-main-menu')
            assert 'Continue' not in [item.label for item in app.states.current.menu.items]
            press(pygame.K_RETURN)
            capture('02-character-menu-background')
            press(pygame.K_RIGHT)
            press(pygame.K_RETURN)
            shore = app.states.current
            assert isinstance(shore, HarborState)
            # Prepared owned items/catches for UI inspection, isolated from earned playthroughs.
            p = app.progress
            p.owned_rods.append('copper_rod')
            p.bait_quantities = {'worm': 3, 'shrimp': 2}
            p.inventory_fish = [{'fish_id': fish['id'], 'weight_kg': (fish['weight_min_kg'] + fish['weight_max_kg']) / 2}
                for fish in list(app.data.regional_fish('level_01'))[:3] for _ in range(4)]
            shore.player.x = p.player_x = 645
            shore.camera = app.world.camera_for(645)
            shore.notice_time = 0
            shore.refresh_hotbar()
            capture('03-wooden-rod-held-and-small-prompt')
            keys = defaultdict(bool)
            with patch('pygame.key.get_pressed', return_value=keys):
                for direction, key in (('right', pygame.K_d), ('left', pygame.K_a)):
                    keys.clear()
                    keys[key] = True
                    app.states.update(.14)
                    capture('04-walk-rod-' + direction)
                keys.clear()
                app.states.update(0)
                click(shore.hotbar_slot_rect(1))
                assert isinstance(app.states.current, BagState)
                assert app.states.current.TABS == ('rods', 'bait')
                capture('05-bag-equipment-only')
                press(pygame.K_DOWN)
                press(pygame.K_RETURN)
                press(pygame.K_TAB)
                capture('06-bag-bait')
                press(pygame.K_RETURN)
                press(pygame.K_2)
                assert shore.using_rod and shore.player.held_rod_id == 'copper_rod'
                capture('07-copper-rod-visible')
                assert app.saves.load().equipped_rod == 'copper_rod'
                click(shore.hotbar_slot_rect(2))
                assert isinstance(app.states.current, FishIndexState)
                capture('08-index-slot-three')
                press(pygame.K_3)
                assert shore.using_rod
                press(pygame.K_1)
                before = copy.deepcopy(p.to_dict())
                press(pygame.K_f)
                assert app.states.current is shore and p.to_dict() == before
                assert shore.player.held_rod_id is None
                capture('09-not-holding-rod-cast-blocked')
                press(pygame.K_1)
                press(pygame.K_BACKQUOTE)
                inventory = app.states.current
                assert isinstance(inventory, FishInventoryState)
                capture('10-expanded-fish-inventory')
                click(inventory.fish_slot_rect(8))
                assert inventory.selected == 8
                capture('11-inspect-caught-fish')
                frozen = copy.deepcopy(p.to_dict())
                app.states.update(1)
                assert p.to_dict() == frozen
                press(pygame.K_BACKQUOTE)
                press(pygame.K_f)
                fishing = app.states.current
                assert isinstance(fishing, FishingState)
                assert fishing.session.rod['id'] == 'copper_rod' and fishing.session.bait['id'] == 'worm'
                capture('12-casting-smaller-text')
                for _ in range(2000):
                    shake_input(app)
                    app.states.update(1 / 60)
                    if fishing.session.state == 'shaking':
                        capture('13-shake-smaller-text')
                        break
                for _ in range(2000):
                    shake_input(app)
                    app.states.update(1 / 60)
                    if fishing.session.state == 'bite': break
                press(pygame.K_SPACE)
                capture('14-approved-vertical-reel')
                press(pygame.K_ESCAPE)
                app.states.current.to_menu()
                assert isinstance(app.states.current, MainMenuState)
                assert app.states.current.menu.items[0].label == 'Continue'
                capture('15-main-menu-save-available')
            report = {'driver': pygame.display.get_driver(), 'dedicated_start_layout': True,
                'equipment_slots_1_2_3': True, 'separate_fish_inventory': True,
                'equipped_rod_visible_idle_and_walk': True, 'held_rod_required_to_cast': True,
                'actual_cast_uses_saved_gear': True, 'captures': captures}
            report['continue_only_with_valid_save'] = True
            (args.output / 'results.json').write_text(json.dumps(report, indent=2), encoding='utf-8')
            print(json.dumps(report, indent=2))
        finally:
            app.close()


if __name__ == '__main__':
    main()
