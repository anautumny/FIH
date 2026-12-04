"""Indexed views of the game databases; no game logic in asset files."""
class GameData:
    def __init__(self, assets):
        self.fish = {f["id"]: f for f in assets.json('data/catalogs/fish.json')}
        self.rods = {r["id"]: r for r in assets.json('data/catalogs/rods.json')}
        self.baits = {b["id"]: b for b in assets.json('data/catalogs/baits.json')}
        self.bosses = {b["id"]: b for b in assets.json('data/catalogs/bosses.json')}
        self.levels = {r["id"]: r for r in assets.json('data/catalogs/levels.json')}
        for rod in self.rods.values():
            bonus = rod.get('progress_speed_bonus_pct')
            if type(bonus) is not int or not 0 <= bonus <= 30:
                raise ValueError(f"Invalid rod progress-speed bonus: {rod['id']}")
        for bait in self.baits.values():
            for key, limit in (('resilience_bonus_pct', 30), ('control_bonus_pct', 15)):
                bonus = bait.get(key, 0)
                if type(bonus) is not int or not 0 <= bonus <= limit:
                    raise ValueError(f"Invalid bait handling bonus: {bait['id']}")
        from fih.world.clock import SEASONS
        from fih.world.weather import WEATHER_TYPES
        for fish in self.fish.values():
            if (fish.get('kind') not in ('regular','secret','trash','regional_boss','final_boss')
                    or (fish['kind']=='secret') != (fish.get('rarity')=='secret')
                    or (fish['kind']=='trash') != (fish.get('rarity')=='trash')):
                raise ValueError(f"Invalid fish category: {fish['id']}")
            penalty = fish.get('progress_speed_penalty_pct')
            resilience = fish.get('resilience_pct')
            if type(resilience) is not int or not 0 <= resilience <= 90:
                raise ValueError(f"Invalid fish resilience: {fish['id']}")
            if type(penalty) is not int or not 0 <= penalty <= 90:
                raise ValueError(f"Invalid progress-speed penalty: {fish['id']}")
            optional=fish['kind'] in ('secret','trash')
            if fish.get('global_catch'):
                if not optional or fish.get('level_id')!='global' or fish.get('spot_id')!='any':
                    raise ValueError(f"Invalid global catch: {fish['id']}")
            elif fish.get('level_id') not in self.levels:
                raise ValueError(f"Unknown catch region: {fish['id']}")
            if optional:
                from fih.fishing.rules import optional_bite_chance
                if (any(fish.get(key)!='any' for key in ('preferred_bait','preferred_season','preferred_time','preferred_weather'))
                        or fish.get('fixed_bite_chance')!=optional_bite_chance(fish)):
                    raise ValueError(f"Optional catch odds must be fixed, with Any preferences: {fish['id']}")
            if ((not optional and (fish.get('preferred_season') not in SEASONS
                    or fish.get('preferred_weather') not in WEATHER_TYPES
                    or fish.get('preferred_time') not in ('day', 'night')
                    or fish.get('preferred_bait') not in self.baits))
                    or not isinstance(fish.get('discovery_hint'), str) or not fish['discovery_hint'].strip()):
                raise ValueError(f"Invalid fishing preferences or clue: {fish['id']}")
        for boss in self.bosses.values():
            if boss.get('resilience_pct') != self.fish[boss['id']]['resilience_pct']:
                raise ValueError(f"Boss resilience differs from its fish profile: {boss['id']}")
            if boss.get('progress_speed_penalty_pct') != self.fish[boss['id']]['progress_speed_penalty_pct']:
                raise ValueError(f"Boss progress-speed penalty differs from its fish profile: {boss['id']}")

    def regional_fish(self, level_id):
        """Required collection only; discovered secrets are separate optional rows."""
        return tuple(f for f in self.fish.values() if f["level_id"] == level_id and f['kind'] not in ('secret','trash'))

    def optional_fish(self, level_id):
        return tuple(f for f in self.fish.values() if f['kind'] in ('secret','trash')
                     and (f.get('global_catch',False) or f['level_id']==level_id))

    @property
    def indexed_fish(self):
        return tuple(f for f in self.fish.values() if f['kind'] not in ('secret','trash'))

    def original_regional_fish(self, level_id):
        # Completed adventures keep their already-earned milestones after a
        # content expansion. New boss captures still require the current index.
        return tuple(f for f in self.regional_fish(level_id) if not f.get('expansion'))
