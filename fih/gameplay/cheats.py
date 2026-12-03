"""Pure progress changes for hidden commands; no display or file operations."""
from copy import deepcopy
from fih.fishing.rules import boss_rod_ready


BOSS_CODES = {
    'BOSSBALARING': 'level_01',
    'BOSSBANAGO': 'level_02',
    'BOSSSIPALAY': 'level_03',
    'BOSSPATAG': 'level_04',
    'BOSSMAMBULAC': 'level_05',
    'BOSSABYSS': 'final_boss',
}


def discover_boss(data, progress, boss_id):
    if boss_id not in progress.captured_bosses:
        progress.captured_bosses.append(boss_id)
    progress.discoveries.setdefault(boss_id, 1)
    progress.store_boss(data, boss_id)


def code_region(code, current_region):
    code = code.strip().upper()
    if code != 'BALIKPASSION' and code != 'BOSS' and code not in BOSS_CODES:
        raise ValueError('Unknown code.')
    return ('final_boss' if code == 'BALIKPASSION' else
            current_region if code == 'BOSS' else BOSS_CODES[code])


def prepare_code(data, original, code, spawn_x):
    """Return a changed copy; the application decides when to persist it."""
    code = code.strip().upper()
    region = code_region(code, original.current_region)
    progress = deepcopy(original)
    order = list(data.levels)

    if code == 'BALIKPASSION':
        progress.gold += 1_000_000
        progress.unlocked_regions = order.copy()
        progress.completed_regions = order[:-1]
        progress.owned_rods = list(data.rods)
        progress.equipped_rod = 'leviathan_rod'
        for bait_id in data.baits:
            progress.bait_quantities[bait_id] = max(100, progress.bait_quantities.get(bait_id, 0))
        for fish_id in data.fish:
            progress.discoveries.setdefault(fish_id, 1)
        for boss_id in data.bosses:
            discover_boss(data, progress, boss_id)
    else:
        target = order.index(region)
        # A direct trip still satisfies the existing save format: complete the
        # preceding islands, while leaving the selected boss for the player.
        for previous in order[:target]:
            for fish in data.regional_fish(previous):
                progress.discoveries.setdefault(fish['id'], 1)
            discover_boss(data, progress, data.levels[previous]['boss_id'])
        completed = set(progress.completed_regions) | set(order[:target])
        progress.completed_regions = [level for level in order[:-1] if level in completed]
        progress.unlocked_regions = order[:min(6, len(progress.completed_regions) + 1)]
        boss_id = data.levels[region]['boss_id']
        rod_id = data.fish[boss_id]['required_rod_id']
        if not boss_rod_ready(data.fish[boss_id], data.rods.get(progress.equipped_rod)):
            if rod_id not in progress.owned_rods:
                progress.owned_rods.append(rod_id)
            progress.equipped_rod = rod_id

    progress.current_region = region
    progress.player_x = float(spawn_x)
    return progress
