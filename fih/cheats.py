"""Hidden adventure commands, using valid saves and normal boss encounters."""
from copy import deepcopy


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


def apply_code(app, code):
    code = code.strip().upper()
    if app.progress is None:
        raise ValueError('Start an adventure first.')
    if code != 'BALIKPASSION' and code != 'BOSS' and code not in BOSS_CODES:
        raise ValueError('Unknown code.')
    region = ('final_boss' if code == 'BALIKPASSION' else
              app.progress.current_region if code == 'BOSS' else BOSS_CODES[code])
    world = app.get_world(region)
    # Finish any earned catch before replacing the active screen.
    if not app.save_progress():
        raise ValueError('Could not save. Code was not applied.')
    data = app.data
    progress = deepcopy(app.progress)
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
        if rod_id not in progress.owned_rods:
            progress.owned_rods.append(rod_id)
        progress.equipped_rod = rod_id

    progress.current_region = region
    progress.player_x = float(world.map['spawn'][0])
    if not app.saves.save(progress):
        raise ValueError('Could not save. Code was not applied.')
    app.progress = progress
    app.world = world
    if code == 'BALIKPASSION':
        from .screens.abyss import VictoryState
        app.states.reset(VictoryState(app))
    else:
        from .screens.harbor import HarborState
        from .screens.abyss import AbyssState
        from .screens.boss import BossState
        shore = AbyssState(app) if region == 'final_boss' else HarborState(app)
        app.states.reset(shore)
        app.states.push(BossState(app, shore, boss_id))
