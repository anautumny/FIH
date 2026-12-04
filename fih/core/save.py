"""Versioned progress with validation and atomic writes. No Pygame dependency."""
from __future__ import annotations

from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone
import json
import math
import os
import random
from pathlib import Path
import shutil
import tempfile

SCHEMA_VERSION = 1


@dataclass
class Progress:
    character: str = "boy"
    current_region: str = "level_01"
    gold: int = 0
    owned_rods: list[str] = field(default_factory=lambda: ["wooden_rod"])
    equipped_rod: str | None = "wooden_rod"
    bait_quantities: dict[str, int] = field(default_factory=dict)
    equipped_bait: str | None = None
    inventory_fish: list[dict] = field(default_factory=list)
    discoveries: dict[str, int] = field(default_factory=dict)
    completed_regions: list[str] = field(default_factory=list)
    unlocked_regions: list[str] = field(default_factory=lambda: ["level_01"])
    captured_bosses: list[str] = field(default_factory=list)
    day: int = 1
    time_minutes: float = 480.0
    duplicate_streak: int = 0
    player_x: float = 76.0
    weather_seed: int = field(default_factory=lambda: random.SystemRandom().randrange(2**31))
    boss_inventory_version: int = 1
    ending_seen: bool = False

    def to_dict(self):
        return {"version": SCHEMA_VERSION, **asdict(self)}

    @classmethod
    def from_dict(cls, document, data):
        if (not isinstance(document, dict) or type(document.get("version")) is not int
                or document["version"] != SCHEMA_VERSION):
            raise ValueError("Unsupported save format")
        values = {key: document[key] for key in cls.__dataclass_fields__ if key not in ('weather_seed','boss_inventory_version','ending_seen')}
        values['weather_seed'] = document.get('weather_seed', 0)
        values['boss_inventory_version'] = document.get('boss_inventory_version',0)
        values['ending_seen'] = document.get('ending_seen', 'abyssal_serpent' in document.get('captured_bosses', []))
        progress = cls(**values)
        progress.validate(data)
        if progress.boss_inventory_version==0:
            for boss_id in progress.captured_bosses:
                progress.store_boss(data,boss_id)
            progress.boss_inventory_version=1
            progress.validate(data)
        return progress

    def store_boss(self,data,boss_id):
        """One protected inventory stack per boss, retaining favorite/held refs."""
        count=self.discoveries[boss_id]
        catch=next((c for c in self.inventory_fish if c['fish_id']==boss_id),None)
        if catch is None:
            catch={'fish_id':boss_id,'weight_kg':data.fish[boss_id]['weight_max_kg']}
            self.inventory_fish.append(catch)
        catch['quantity']=count

    def validate(self, data):
        def require(condition, message):
            if not condition:
                raise ValueError(message)

        def integer(value, minimum=0):
            return type(value) is int and value >= minimum

        def number(value):
            try:
                return type(value) in (int, float) and math.isfinite(value)
            except OverflowError:
                return False

        def ids(values, allowed):
            return (isinstance(values, list) and all(isinstance(v, str) for v in values)
                    and len(set(values)) == len(values) and set(values).issubset(allowed))

        require(self.character in ("boy", "girl"), "Invalid character")
        require(integer(self.gold) and integer(self.day, 1) and integer(self.duplicate_streak),
                "Invalid gold, day or duplicate streak")
        require(number(self.time_minutes) and 0 <= self.time_minutes < 1440, "Invalid time")
        from fih.world.clock import WorldClock
        try:
            seconds = WorldClock(self).effect_seconds
        except OverflowError:
            seconds = math.inf
        # Reject corrupt clocks before Continue reaches trigonometry/particles.
        # Real saves have ample headroom: even millions of years fit this bound.
        require(math.isfinite(seconds) and math.ulp(seconds) <= 1/60,
                "Game clock cannot represent animation time safely")
        require(integer(self.weather_seed) and self.weather_seed < 2**31, 'Invalid weather seed')
        require(type(self.boss_inventory_version) is int and self.boss_inventory_version in (0,1),'Invalid boss inventory version')
        require(number(self.player_x), "Invalid player position")
        require(ids(self.owned_rods, data.rods) and bool(self.owned_rods), "Invalid owned rods")
        require(self.equipped_rod is None or (isinstance(self.equipped_rod, str) and self.equipped_rod in self.owned_rods),
                "Equipped rod must be owned")
        require(isinstance(self.bait_quantities, dict) and
                all(k in data.baits and integer(v) for k, v in self.bait_quantities.items()),
                "Invalid bait quantities")
        require(self.equipped_bait is None or (isinstance(self.equipped_bait, str) and
                self.bait_quantities.get(self.equipped_bait, 0) > 0), "Invalid equipped bait")
        require(isinstance(self.discoveries, dict) and
                all(k in data.fish and integer(v, 1) for k, v in self.discoveries.items()),
                "Invalid discoveries")
        require(ids(self.captured_bosses, data.bosses) and
                set(self.captured_bosses).issubset(self.discoveries), "Invalid boss captures")
        require(type(self.ending_seen) is bool and
                (not self.ending_seen or 'abyssal_serpent' in self.captured_bosses), 'Invalid ending flag')
        require(ids(self.completed_regions, data.levels), "Invalid completed regions")
        ordered = list(data.levels)
        regional = ordered[:5]
        complete_count = len(self.completed_regions)
        require(set(self.completed_regions) == set(regional[:complete_count]),
                "Regions must be completed in order")
        for region in self.completed_regions:
            require(all(f["id"] in self.discoveries for f in data.original_regional_fish(region)) and
                    data.levels[region]["boss_id"] in self.captured_bosses,
                    "Region completion requires its entire index and boss")
        for boss_id in self.captured_bosses:
            region = data.fish[boss_id]["level_id"]
            require(region in self.unlocked_regions if region != "final_boss" else complete_count == 5,
                    "Captured bosses require an unlocked region")
        require(all(f["kind"] in ("regular","secret","trash") or f["id"] in self.captured_bosses
                    for f in data.fish.values() if f["id"] in self.discoveries),
                "Legendary discoveries require a captured boss")
        require("leviathan_rod" not in self.owned_rods or "abyssal_serpent" in self.captured_bosses,
                "Leviathan Rod requires final completion")
        require(ids(self.unlocked_regions, data.levels) and
                set(self.unlocked_regions) == set(ordered[:min(6, complete_count + 1)]),
                "Unlocks must follow regional completion")
        require(isinstance(self.current_region, str) and self.current_region in self.unlocked_regions,
                "Current region is locked")
        require(isinstance(self.inventory_fish, list), "Invalid fish inventory")
        boss_stacks=set()
        for catch in self.inventory_fish:
            require(isinstance(catch, dict) and isinstance(catch.get("fish_id"), str)
                    and catch.get("fish_id") in data.fish, "Invalid catch species")
            species = data.fish[catch["fish_id"]]
            weight = catch.get("weight_kg")
            require(type(catch.get('favorite', False)) is bool, 'Invalid catch favorite flag')
            trophy=species['kind'] in ('regional_boss','final_boss')
            quantity=catch.get('quantity',1)
            require(integer(quantity,1) and (trophy or quantity==1),'Invalid catch quantity')
            if trophy:
                require(species['id'] in self.captured_bosses and species['id'] not in boss_stacks
                        and quantity<=self.discoveries[species['id']],'Invalid boss inventory stack')
                boss_stacks.add(species['id'])
            require((species["sellable"] or trophy) and number(weight) and
                    (.01 if species['kind'] in ('secret','trash') else species["weight_min_kg"]) <= weight <= species["weight_max_kg"],
                    "Invalid catch weight")


class SaveManager:
    def __init__(self, path, data):
        self.path = Path(path)
        self.data = data
        self.error = ""
        self._invalid_existing = False

    def load(self):
        self.error = ""
        self._invalid_existing = False
        if not self.path.exists():
            return None
        try:
            document = json.loads(self.path.read_text(encoding="utf-8"))
            return Progress.from_dict(document, self.data)
        except (OSError, ValueError, KeyError, TypeError, OverflowError, RecursionError) as exc:
            self._invalid_existing = True
            self.error = f"Saved progress could not be read: {exc}"
            return None

    def save(self, progress):
        """Keep old progress intact if validation or writing fails."""
        temporary = None
        try:
            progress.validate(self.data)
            serialized = json.dumps(progress.to_dict(), indent=2, allow_nan=False) + "\n"
            self.path.parent.mkdir(parents=True, exist_ok=True)
            if self._invalid_existing and self.path.exists():
                stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%fZ")
                shutil.copy2(self.path, self.path.with_name(f"{self.path.stem}.broken-{stamp}.json"))
            with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", dir=self.path.parent,
                                             prefix=self.path.name + ".", suffix=".tmp", delete=False) as stream:
                temporary = Path(stream.name)
                stream.write(serialized)
                stream.flush()
                os.fsync(stream.fileno())
            os.replace(temporary, self.path)
            self.error = ""
            self._invalid_existing = False
            return True
        except (OSError, ValueError, TypeError, OverflowError, RecursionError) as exc:
            self.error = f"Progress could not be saved: {exc}"
            return False
        finally:
            if temporary and temporary.exists():
                try:
                    temporary.unlink()
                except OSError:
                    # A locked temporary file must not hide the original save error.
                    pass
