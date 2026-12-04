"""FIH data-driven fishing rules; standard library only, independent of Pygame.
Copy into scripts/ if desired. Caller handles money, time, bait consumption,
minigame, inventory, duplicate streak and saved progression.
"""
import math
import random

RANK = {'common': 0, 'uncommon': 1, 'rare': 2, 'epic': 3}
SEASON_BONUS = 2.0
TIME_BONUS = 1.5
WEATHER_BONUS = 1.5
SECRET_BITE_CHANCE = .0012
TRASH_BITE_CHANCE = .005


def baited_rod(rod, bait=None):
    """Temporary handling aid; bait improves remaining resilience, never capacity."""
    resilience = bait.get('resilience_bonus_pct', 0) if bait else 0
    control = bait.get('control_bonus_pct', 0) if bait else 0
    if not resilience and not control:
        return rod
    effective = dict(rod)
    base = max(0, min(90, rod['resilience_pct']))
    effective['movement_resilience_pct'] = rod['resilience_pct']
    effective['bait_calm_pct'] = resilience
    effective['resilience_pct'] = min(90, base + (100-base) * resilience / 100)
    effective['control_pct'] = min(100, rod['control_pct'] + control)
    return effective


def preference_multiplier(fish, bait=None, time=None, season=None, weather=None):
    """Matching preferences multiply selection weight; mismatches never penalize."""
    if fish.get('kind') in ('secret','trash'):
        return 1.0
    multiplier = 1.0
    if bait and fish['preferred_bait'] == bait['id']:
        multiplier *= 1 + bait['preferred_luck_bonus_pct'] / 100
    if time is not None and fish.get('preferred_time', fish.get('time')) == time:
        multiplier *= TIME_BONUS
    if season is not None and fish.get('preferred_season') == season:
        multiplier *= SEASON_BONUS
    if weather is not None and fish.get('preferred_weather') == weather:
        multiplier *= WEATHER_BONUS
    return multiplier


def eligible_fish(fish, rod, level_id, spot_id, time):
    return [f for f in fish if f['kind'] == 'regular'
            and f['level_id'] == level_id and f['spot_id'] == spot_id
            and f['weight_min_kg'] <= rod['max_kg']]


def bite_distribution(fish, rod, bait, level_id, spot_id, time,
                      discovered=(), duplicate_streak=0, *, season=None, weather=None):
    """Return (fish, probability) pairs. bait is None if not equipped/owned."""
    candidates = eligible_fish(fish, rod, level_id, spot_id, time)
    missing = [f for f in candidates if f['id'] not in discovered]
    if duplicate_streak >= 10 and missing:
        candidates = missing
    luck = rod['luck_pct'] + (bait['universal_luck_bonus_pct'] if bait else 0)
    weights = []
    for f in candidates:
        w = f['base_bite_weight'] * (1 + luck / 100 * RANK[f['rarity']] / 3)
        w *= preference_multiplier(f, bait, time, season, weather)
        if duplicate_streak >= 5 and f['id'] not in discovered:
            w *= 2
        weights.append(w)
    total = sum(weights)
    return [(f, w / total) for f, w in zip(candidates, weights)] if total else []


def roll_bite(fish, rod, bait, level_id, spot_id, time,
              discovered=(), duplicate_streak=0, rng=None, *, season=None, weather=None):
    rng = rng or random
    distribution = bite_distribution(fish, rod, bait, level_id, spot_id, time,
                                     discovered, duplicate_streak, season=season, weather=weather)
    if not distribution:
        return None
    f = rng.choices([f for f, _ in distribution], [p for _, p in distribution])[0]
    # sample on a 0.01 kg grid, never exceeding rod capacity after rounding
    lo = math.ceil(f['weight_min_kg'] * 100 - 1e-8)
    hi = math.floor(min(f['weight_max_kg'], rod['max_kg']) * 100 + 1e-8)
    if lo > hi:
        return None
    return {'fish_id': f['id'], 'weight_kg': rng.randint(lo, hi) / 100,
            'rarity': f['rarity']}


def sale_value(fish, weight_kg):
    if not fish['sellable']:
        raise ValueError('Legendary fish are permanent trophies, not sellable')
    try:
        valid = (type(weight_kg) in (int, float) and math.isfinite(weight_kg)
                 and (.01 if fish['kind'] in ('secret','trash') else fish['weight_min_kg']) <= weight_kg <= fish['weight_max_kg'])
    except OverflowError:
        valid = False
    if not valid:
        raise ValueError('Invalid fish weight')
    if weight_kg < fish['weight_min_kg']:
        # Small-rod optional catches must not pay a giant specimen's base price.
        return max(1, round(fish['min_sell_gold'] * weight_kg / fish['weight_min_kg']))
    # Weight is rolled once at the bite. Viewing a shop or loading a save never
    # rerolls a price, and small species no longer all hit the old price floor.
    return round(fish['min_sell_gold'] +
                 (weight_kg-fish['weight_min_kg'])*fish['sell_gold_per_kg'])


def secret_bite_chance(fish, rod, bait=None, *, time=None, season=None, weather=None):
    """Fixed absolute chance per eligible bite; no preferences, luck or pity."""
    return SECRET_BITE_CHANCE


def optional_bite_chance(fish):
    """Absolute novelty odds, independent of bait, luck and collection pity."""
    return {'secret':SECRET_BITE_CHANCE, 'trash':TRASH_BITE_CHANCE}[fish['kind']]


def optional_weight_bounds(fish, rod):
    """Centigram-grid bounds: any rod can land a capacity-sized optional catch."""
    upper = min(fish['weight_max_kg'], rod['max_kg'])
    lower = fish['weight_min_kg']
    if upper < lower:
        lower *= upper / fish['weight_max_kg']
    return max(1, math.ceil(lower*100-1e-8)), math.floor(upper*100+1e-8)


def bite_wait_seconds(rod, bait=None, rng=None):
    """Legacy preview wait; the integrated game uses shake_hits_required."""
    rng = rng or random
    speed = rod['lure_speed_pct'] + (bait['lure_speed_bonus_pct'] if bait else 0)
    return max(0.6, rng.uniform(2, 5) * (1 - min(80, speed) / 100))


def shake_hits_required(rod, bait=None):
    """Lure continuously reduces shake work; timing still decides tap credit."""
    speed = rod['lure_speed_pct'] + (bait['lure_speed_bonus_pct'] if bait else 0)
    remaining = 1 - max(0, min(90, speed)) / 100
    return max(2.0, round(18 * remaining * remaining, 3))


def boss_bite_chance(boss, rod, bait=None, *, time=None, season=None, weather=None):
    """Legendary selection against 90 ordinary-bite weight; caller checks gates."""
    luck = rod['luck_pct'] + (bait['universal_luck_bonus_pct'] if bait else 0)
    weight = boss['base_bite_weight'] * (1 + luck / 100)
    weight *= preference_multiplier(boss, bait, time, season, weather)
    return weight / (90 + weight) if weight > 0 else 0.0


from fih.fishing.reeling import control_height, progress_loss


def target_width(base_width, rod, bar_width):
    """Legacy helper; use control_height for vertical reeling."""
    return min(bar_width, base_width * (1 + rod['control_pct'] / 100))


def line_damage(base_damage, rod):
    return max(1, round(base_damage * (1 - rod['resilience_pct'] / 100)))


def boss_rod_ready(boss, rod):
    """Capacity determines eligibility; the named rod is a suggested minimum."""
    return rod is not None and rod['max_kg'] >= boss['weight_max_kg']


def regional_boss_ready(boss, fish, rod, discovered, level_id, spot_id, time):
    return (boss['kind'] == 'regional_boss' and boss['level_id'] == level_id
            and boss_rod_ready(boss, rod)
            and spot_id == boss['spot_id'])


def final_boss_ready(boss, rod, completed_levels):
    return (boss['kind'] == 'final_boss' and boss_rod_ready(boss, rod)
            and {f'level_{n:02}' for n in range(1, 6)}.issubset(completed_levels))
