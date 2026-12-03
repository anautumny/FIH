"""Casting, lure-based shake prompts and regular/legendary bite lifecycle."""
import random

from fih.fishing.rules import bite_distribution, shake_hits_required, roll_bite, boss_bite_chance, optional_bite_chance, optional_weight_bounds, baited_rod
from fih.fishing.reeling import Reeling
from fih.gameplay.progression import Progression
from fih.fishing.shake import ShakeSequence
from fih.gameplay.inventory import fish_bag_full, full_bag_message
from fih.world.clock import WorldClock


class FishingSession:
    CAST_SECONDS=3/8
    def __init__(self, data, progress, spot_id, period, rng=None):
        self.data, self.progress, self.spot_id = data, progress, spot_id
        if progress.equipped_rod is None or progress.equipped_rod not in progress.owned_rods:
            raise ValueError('Equip a rod in your Bag (I) before casting.')
        if fish_bag_full(progress):
            raise ValueError(full_bag_message(progress))
        self.rng = rng or random.Random()
        self.clock = WorldClock(progress)
        self.rod = data.rods[progress.equipped_rod]
        self.bait = data.baits.get(progress.equipped_bait) if progress.bait_quantities.get(progress.equipped_bait, 0) else None
        self.reeling_rod = baited_rod(self.rod, self.bait)
        self.boss = data.fish[data.levels[progress.current_region]['boss_id']]
        self.rules = Progression(data, progress, lambda _: True)
        # Legendary waters also contain the region's ordinary fish. Existing
        # regular spots retain their species and capacity filters. Preferences boost weight.
        self.pool = tuple(f for f in data.fish.values() if f['kind'] == 'regular' and f['level_id'] == progress.current_region)
        self.pool_spot = spot_id
        self.secret = next((f for f in data.fish.values() if f['kind']=='secret'
            and f['level_id']==progress.current_region
            and spot_id in (f['spot_id'],self.boss['spot_id'])),None)
        self.optional_distribution=tuple((fish,optional_bite_chance(fish)) for fish in data.fish.values()
            if fish['kind'] in ('secret','trash')
            and (fish.get('global_catch',False) or fish is self.secret))
        self.optional_probability=sum(chance for fish,chance in self.optional_distribution)
        if spot_id == self.boss['spot_id']:
            self.pool = tuple(dict(f, spot_id=spot_id) for f in self.pool)
        self.empty = False
        if (not bite_distribution(self.pool, self.rod, self.bait, progress.current_region, self.pool_spot, period)
                and not self.optional_distribution and not self.rules.boss_ready(self.boss['id'], spot_id, period)):
            raise ValueError("No eligible fish here. Check your rod capacity and fishing spot.")
        self.state, self.timer = "casting", 0.0
        self.shake = ShakeSequence(shake_hits_required(self.rod, self.bait))
        self.catch = self.species = self.reel = None
        self.catch_probability = 0.0
        self.new_discovery = False

    def press_shake(self, key):
        return self.state == 'shaking' and self.shake.press(key)

    def retrieve(self):
        # Only an empty line can be pulled back; a bite commits the encounter.
        if self.state not in ('casting', 'shaking'):
            return False
        self.state, self.timer = 'retrieving', 0.0
        return True

    def hook(self):
        if self.state == "bite":
            if self.species['kind'] in ('regional_boss','final_boss'):
                self.state, self.timer = "boss_hooked", 0.0
                return True
            self.reel = Reeling(self.reeling_rod, self.species, rng=self.rng)
            self.state, self.timer = "reeling", 0.0
            return True
        return False

    def tick(self, dt, held, period):
        """Return one transition event; terminal states never grant a catch twice."""
        if self.state in ("caught", "escaped", "boss_hooked", 'cancelled'):
            return None
        self.timer += dt
        if self.state == 'retrieving':
            if self.timer >= .4:
                self.state = 'cancelled'
                return 'cancelled'
            return None
        if self.state == "casting" and self.timer >= self.CAST_SECONDS:
            self.state, self.timer = "shaking", 0.0
            return "splash"
        if self.state == 'shaking':
            self.shake.tick(dt)
            if not self.shake.complete:
                return None
            active_time = 'night' if self.progress.current_region == 'final_boss' else period
            season, weather = self.clock.season, self.clock.weather
            boss_ready = self.rules.boss_ready(self.boss['id'], self.spot_id, period)
            boss_probability = (boss_bite_chance(self.boss, self.rod, self.bait,
                time=active_time, season=season, weather=weather) if boss_ready else 0.0)
            # Every optional catch owns a disjoint fixed interval. Adding a
            # global novelty never dilutes a regional secret or boosts a boss.
            boss_probability=min(boss_probability,1-self.optional_probability)
            special_roll=self.rng.random() if boss_ready or self.optional_distribution else 1.0
            if boss_ready and special_roll < boss_probability:
                self.catch = {'fish_id': self.boss['id'], 'weight_kg': self.boss['weight_max_kg'], 'rarity': 'legendary'}
                self.catch_probability = boss_probability
            else:
                boundary=boss_probability
                for fish,chance in self.optional_distribution:
                    boundary+=chance
                    if special_roll < boundary:
                        lo,hi=optional_weight_bounds(fish,self.rod)
                        self.catch={'fish_id':fish['id'],'weight_kg':self.rng.randint(lo,hi)/100,'rarity':fish['rarity']}
                        self.catch_probability=chance
                        break
                if self.catch is None:
                    self.catch = roll_bite(self.pool, self.rod, self.bait,
                                       self.progress.current_region, self.pool_spot, active_time,
                                       self.progress.discoveries, self.progress.duplicate_streak, self.rng,
                                       season=season, weather=weather)
                if self.catch and self.catch['rarity'] not in ('secret','trash'):
                    distribution = bite_distribution(self.pool, self.rod, self.bait,
                        self.progress.current_region, self.pool_spot, active_time,
                        self.progress.discoveries, self.progress.duplicate_streak,
                        season=season, weather=weather)
                    self.catch_probability = (1 - boss_probability - self.optional_probability) * next(
                        probability for fish, probability in distribution if fish['id'] == self.catch['fish_id'])
            if self.catch is None:
                self.state, self.timer, self.empty = "escaped", 0.0, True
                return "no_bite"
            self.species = self.data.fish[self.catch["fish_id"]]
            if self.bait:
                bait_id = self.bait["id"]
                self.progress.bait_quantities[bait_id] -= 1
                if self.progress.bait_quantities[bait_id] == 0:
                    self.progress.equipped_bait = None
            self.state, self.timer = "bite", 0.0
            return "bite"
        if self.state == "bite" and self.timer >= 3:
            self.state = "escaped"
            return "escaped"
        if self.state == "reeling":
            result = self.reel.tick(dt, held)
            if result == "caught":
                fish_id = self.catch["fish_id"]
                previous = self.progress.discoveries.get(fish_id, 0)
                self.new_discovery = previous == 0
                if self.species['kind']=='regular':
                    self.progress.duplicate_streak = self.progress.duplicate_streak + 1 if previous else 0
                self.progress.discoveries[fish_id] = previous + 1
                self.progress.inventory_fish.append({"fish_id": fish_id, "weight_kg": self.catch["weight_kg"]})
                self.rules.complete_region(self.progress.current_region)
                self.state = "caught"
                return "caught"
            if result == "escaped":
                self.state = "escaped"
                return "escaped"
        return None
