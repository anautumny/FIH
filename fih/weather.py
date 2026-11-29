"""Shared weather IDs, readable names and smoothly blended effect strengths."""

# Keep drizzle/fog IDs for existing authored fish preferences.
WEATHER_TYPES = ('clear', 'cloudy', 'drizzle', 'storm', 'thunder', 'fog')
WEATHER_LABELS = dict(zip(WEATHER_TYPES, ('Clear', 'Cloudy', 'Raining', 'Storming', 'Thunder', 'Foggy')))
RAIN = {'drizzle': .6, 'storm': 1., 'thunder': .85}
WET = dict.fromkeys(RAIN, 1.)
WIND = {'clear': .05, 'cloudy': .25, 'drizzle': .35, 'storm': 1., 'thunder': .8, 'fog': .08}
CLOUD = {'cloudy': .7, 'drizzle': .55, 'storm': 1., 'thunder': 1., 'fog': .25}


def strength(clock, levels):
    first, second, amount = clock.weather_blend
    return levels.get(first, 0.) * (1 - amount) + levels.get(second, 0.) * amount


def lightning(seconds, region):
    """One brief, soft flash per irregular 24-second window; no render-time RNG."""
    cycle = int(seconds // 24)
    seed = sum(map(ord, region))
    delay = 3 + ((cycle * 71 + seed * 13) % 1400) / 100
    age = seconds % 24 - delay
    return (max(0., 1 - age / .65) if 0 <= age < .65 else 0.,
            65 + (cycle * 97 + seed) % 350)
