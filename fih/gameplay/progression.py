"""Authoritative encounter gates and idempotent permanent rewards."""
from fih.fishing.rules import regional_boss_ready, final_boss_ready
from fih.gameplay.economy import Economy


class Progression:
    def __init__(self, data, progress, save):
        self.data, self.progress, self.save = data, progress, save

    def boss_ready(self, boss_id, spot_id, period):
        p, data = self.progress, self.data
        fish = data.fish[boss_id]
        if p.equipped_rod not in p.owned_rods or p.current_region not in p.unlocked_regions:
            return False
        rod = data.rods[p.equipped_rod]
        if fish["kind"] == "final_boss":
            return (p.current_region == "final_boss" and spot_id == fish["spot_id"]
                    and final_boss_ready(fish, rod, p.completed_regions))
        return regional_boss_ready(fish, data.fish.values(), rod, p.discoveries,
                                    p.current_region, spot_id, period)

    def complete_region(self, region):
        """Unlock only after the full required index, regardless of catch order."""
        p, data = self.progress, self.data
        if (region == 'final_boss' or region in p.completed_regions
                or region not in p.unlocked_regions
                or data.levels[region]['boss_id'] not in p.captured_bosses
                or not all(f['id'] in p.discoveries for f in data.regional_fish(region))):
            return None
        p.completed_regions.append(region)
        order = list(data.levels)
        next_region = order[order.index(region)+1]
        if next_region not in p.unlocked_regions:
            p.unlocked_regions.append(next_region)
        return next_region

    def capture_boss(self, boss_id, *, repeat=False):
        p, data = self.progress, self.data
        first = boss_id not in p.captured_bosses
        if not first and not repeat:
            return False
        fish, boss = data.fish[boss_id], data.bosses[boss_id]
        if not self.boss_ready(boss_id, fish["spot_id"], "night" if fish["time"] == "night" else "day"):
            raise ValueError("Boss requirements are not satisfied.")
        def award():
            if first:
                p.captured_bosses.append(boss_id)
            p.discoveries[boss_id] = p.discoveries.get(boss_id, 0) + 1
            p.store_boss(data,boss_id)
            if boss_id == 'abyssal_serpent':
                p.ending_seen = True
            if first:
                p.gold += boss["reward_gold"]
            if first and boss["reward_rod_id"] and boss["reward_rod_id"] not in p.owned_rods:
                p.owned_rods.append(boss["reward_rod_id"])
            region = fish["level_id"]
            self.complete_region(region)
            return True
        return Economy(data, p, self.save).transaction(award)
