"""Prepared progression for isolated rule/UI checks, never earned playthroughs."""
from fih.core.save import Progress


def prepared_progress(data, region='level_01'):
    p = Progress(current_region=region)
    target = list(data.levels).index(region)
    p.unlocked_regions = list(data.levels)[:target + 1]
    for index, level in enumerate(data.levels.values()):
        if index > target:
            break
        boss = data.fish[level['boss_id']]
        if boss['required_rod_id'] not in p.owned_rods:
            p.owned_rods.append(boss['required_rod_id'])
        for fish in data.regional_fish(level['id']):
            if fish['kind'] == 'regular' or index < target:
                p.discoveries[fish['id']] = 1
        if index < target:
            p.completed_regions.append(level['id'])
            p.captured_bosses.append(boss['id'])
    boss = data.fish[data.levels[region]['boss_id']]
    p.equipped_rod = boss['required_rod_id']
    p.time_minutes = 1200 if boss['time'] == 'night' else 480
    return p
