"""Relaxed clock, five-day seasons and seeded weather derived from saved time."""
from functools import lru_cache
import random
import zlib
from fih.world.weather import WEATHER_TYPES, WEATHER_LABELS

SEASONS = ('spring', 'summer', 'autumn', 'winter')
SEASON_DAYS = 5
WEATHER_WEIGHTS = {'spring': (25, 25, 30, 7, 5, 8), 'summer': (50, 18, 12, 8, 7, 5),
                   'autumn': (20, 30, 22, 10, 6, 12), 'winter': (18, 22, 15, 7, 3, 35)}


def season_for_day(day):
    return SEASONS[((max(1, day) - 1) // SEASON_DAYS) % len(SEASONS)]


def smoothstep(value):
    value = max(0.0, min(1.0, value))
    return value * value * (3 - 2 * value)


@lru_cache(maxsize=256)
def weather_for_slot(slot, region, adventure_seed=0):
    if region == 'final_boss':
        return 'clear'
    day = max(0, slot) // 4 + 1
    weights = list(WEATHER_WEIGHTS[season_for_day(day)])
    if region == 'level_04': weights[5] += 20
    key = f'{slot}:{region}:FIH-weather' if adventure_seed == 0 else f'{slot}:{region}:{adventure_seed}:FIH-weather'
    seed = zlib.crc32(key.encode('ascii'))
    return random.Random(seed).choices(WEATHER_TYPES, weights)[0]


class WorldClock:
    MINUTES_PER_SECOND = .8  # One complete day takes 30 real minutes.
    SEASON_DAYS = SEASON_DAYS
    SEASONS = SEASONS
    PHASE_STARTS = ((240, 'predawn'), (360, 'morning'), (600, 'day'),
                    (900, 'afternoon'), (1020, 'sunset'), (1200, 'night'))
    SKY_KNOTS = ((0, 'night'), (240, 'night'), (360, 'morning'), (600, 'morning'),
                 (780, 'afternoon'), (1020, 'afternoon'), (1110, 'sunset'),
                 (1200, 'night'), (1440, 'night'))

    def __init__(self, progress):
        self.progress = progress

    @property
    def period(self):
        return "day" if 360 <= self.progress.time_minutes < 1200 else "night"

    @property
    def phase(self):
        return next((name for start, name in reversed(self.PHASE_STARTS)
                     if self.progress.time_minutes >= start), 'night')

    @property
    def sky_blend(self):
        minutes = self.progress.time_minutes
        for (start, first), (end, second) in zip(self.SKY_KNOTS, self.SKY_KNOTS[1:]):
            if start <= minutes < end:
                return first, second, smoothstep((minutes - start) / (end - start))
        return 'night', 'night', 0.0

    @property
    def season(self):
        return season_for_day(self.progress.day)

    @property
    def next_season(self):
        return self.SEASONS[(self.SEASONS.index(self.season) + 1) % len(self.SEASONS)]

    @property
    def season_day(self):
        return (self.progress.day - 1) % self.SEASON_DAYS + 1

    @property
    def year(self):
        return (self.progress.day - 1) // (self.SEASON_DAYS * len(self.SEASONS)) + 1

    @property
    def season_minutes_remaining(self):
        return (self.SEASON_DAYS - self.season_day + 1) * 1440 - self.progress.time_minutes

    @property
    def weather(self):
        slot = (self.progress.day - 1) * 4 + int(self.progress.time_minutes // 360)
        return weather_for_slot(slot, self.progress.current_region, self.progress.weather_seed)

    @property
    def weather_label(self):
        return WEATHER_LABELS[self.weather]

    @property
    def weather_blend(self):
        slot = (self.progress.day - 1) * 4 + int(self.progress.time_minutes // 360)
        region = self.progress.current_region
        amount = smoothstep((self.progress.time_minutes % 360) / 30)
        seed = self.progress.weather_seed
        return weather_for_slot(max(0, slot - 1), region, seed), weather_for_slot(slot, region, seed), amount

    @property
    def weather_seconds_remaining(self):
        return (360 - self.progress.time_minutes % 360) / self.MINUTES_PER_SECOND

    @property
    def phase_seconds_remaining(self):
        now = self.progress.time_minutes
        target = next((start for start, _ in self.PHASE_STARTS if start > now), 1440 + 240)
        return (target - now) / self.MINUTES_PER_SECOND

    @property
    def effect_seconds(self):
        return ((self.progress.day - 1) * 1440 + self.progress.time_minutes) / self.MINUTES_PER_SECOND

    def advance(self, dt):
        days, minutes = divmod(self.progress.time_minutes + max(0, dt) * self.MINUTES_PER_SECOND, 1440)
        self.progress.day += int(days)
        self.progress.time_minutes = minutes

    def skip(self):
        target = 1200 if self.period == "day" else 480
        if target <= self.progress.time_minutes:
            self.progress.day += 1
        self.progress.time_minutes = float(target)

    def skip_phase(self):
        target = next((start for start, _ in self.PHASE_STARTS if start > self.progress.time_minutes), None)
        if target is None:
            self.progress.day += 1
            target = self.PHASE_STARTS[0][0]
        self.progress.time_minutes = float(target)
