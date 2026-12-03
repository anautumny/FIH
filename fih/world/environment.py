"""Gentle procedural weather over the original regional artwork."""
import math
import random
import pygame

from fih.core.config import INTERNAL_SIZE
from fih.world.weather import RAIN, WIND, CLOUD, strength, lightning


class WeatherRenderer:
    COLORS = {'clear': (0, 0, 0, 0), 'cloudy': (72, 82, 96, 24),
              'drizzle': (62, 81, 101, 30), 'fog': (159, 173, 177, 42),
              'storm': (45, 59, 78, 63), 'thunder': (40, 53, 73, 72)}

    def __init__(self):
        self.overlay = pygame.Surface(INTERNAL_SIZE, pygame.SRCALPHA)
        self.flash = pygame.Surface(INTERNAL_SIZE, pygame.SRCALPHA)
        self.cloud = pygame.Surface((96, 24), pygame.SRCALPHA)
        for rect in ((20, 4, 33, 12), (44, 0, 28, 14), (6, 12, 84, 9), (0, 19, 96, 3)):
            pygame.draw.rect(self.cloud, (63, 77, 91, 26), rect)
        self.fog_strip = pygame.Surface((480, 48), pygame.SRCALPHA)
        for y in range(48):
            alpha = round(22 * math.sin(math.pi * y / 47) ** 2)
            for x in range(0, 480, 4):
                opacity = round(alpha * (.7 + .3 * math.sin(x * .025 + y * .03)))
                pygame.draw.line(self.fog_strip, (177, 188, 186, opacity), (x, y), (x + 3, y))
        rng = random.Random(3921)
        self.drops = tuple((rng.randrange(480), rng.randrange(270),
                            rng.randrange(65, 100) if index < 58 else rng.randrange(110, 160))
                           for index in range(96))

    def draw(self, surface, clock, *, water_at=None, camera=0):
        first, second, amount = clock.weather_blend
        a, b = self.COLORS[first], self.COLORS[second]
        self.overlay.fill(tuple(round(x + (y - x) * amount) for x, y in zip(a, b)))
        rain, wind = strength(clock, RAIN), strength(clock, WIND)
        fog, cloud = strength(clock, {'fog': 1}), strength(clock, CLOUD)
        seconds = clock.effect_seconds
        if cloud:
            self.cloud.set_alpha(round(cloud * 255))
            for index in range(4):
                x = round((index * 173 - seconds * (3 + index)) % 660) - 150
                self.overlay.blit(self.cloud, (x, 38 + index % 3 * 21))
        if rain > 0:
            sleet = clock.season == 'winter' and clock.progress.current_region == 'level_04'
            for index, (x, y, speed) in enumerate(self.drops[:round(96 * rain)]):
                point = (round((x - seconds * 45) % 480), round((y + seconds * speed) % 270))
                if sleet and index % 2 == 0:
                    pygame.draw.rect(self.overlay, (213, 224, 225, round(135 * rain)), (*point, 2, 2))
                else:
                    pygame.draw.line(self.overlay, (178, 199, 210, round(105 * rain)), point,
                                     (point[0] - 1 - round(wind * 4), point[1] + 3 + round(rain * 4)))
            for i, (x, y, speed) in enumerate(self.drops[::4]):
                px, py = x, 190 + y % 74
                if water_at is not None and not water_at(camera + px, py): continue
                age = (seconds * 1.1 + i * .37) % 1
                width = 3 + round(age * 8)
                pygame.draw.ellipse(self.overlay, (170, 197, 203, round(90 * rain * (1 - age))),
                    (px - width // 2, py, width, 2 + round(age * 2)), 1)
        if wind > .5:
            for index, (x, y, _) in enumerate(self.drops[::8]):
                px = round((x - seconds * 85) % 510) - 15
                py = 65 + y % 145
                pygame.draw.line(self.overlay, (191, 206, 206, round(45 * wind)),
                                 (px, py), (px + 8 + index % 4 * 3, py - 1))
        if fog > 0:
            self.fog_strip.set_alpha(round(255 * fog))
            for index in range(3):
                y = round(90 + index * 55 + math.sin(seconds * .08 + index) * 12)
                drift = round(seconds * (2 + index)) % 480
                self.overlay.blit(self.fog_strip, (-drift, y))
                self.overlay.blit(self.fog_strip, (480 - drift, y))
        surface.blit(self.overlay, (0, 0))
        flash, x = lightning(seconds, clock.progress.current_region)
        flash *= strength(clock, {'thunder': 1})
        if flash:
            # A single soft flash affects the world only; UI is drawn afterward.
            self.flash.fill((209, 219, 231, round(35 * flash)))
            if flash > .7:
                pygame.draw.lines(self.flash, (221, 224, 209, round(180 * flash)), False,
                                  ((x, 6), (x-9, 30), (x+2, 29), (x-13, 61), (x-8, 62), (x-20, 91)), 1)
            surface.blit(self.flash, (0, 0))
