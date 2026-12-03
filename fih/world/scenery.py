"""Cached material/season variants and restrained details over the approved maps."""
import math
import random
from pathlib import PurePosixPath

import pygame

from fih.core.config import INTERNAL_SIZE
from fih.world.weather import WET, WIND, strength


def mix(first, second, amount):
    return tuple(round(a + (b - a) * amount) for a, b in zip(first, second))


def light_anchor(image,x,bottom):
    pixels=[(px,py) for px in range(image.get_width()) for py in range(image.get_height())
            if (c:=image.get_at((px,py))).a and c.r>=175 and c.g>=130 and c.r-c.b>=55]
    if not pixels:return x+image.get_width()/2,bottom-image.get_height()/2
    return (x+sum(px for px,py in pixels)/len(pixels),
            bottom-image.get_height()+sum(py for px,py in pixels)/len(pixels))


class SceneryArt:
    def __init__(self, assets, map_data, region):
        self.region, self.map = region, map_data
        self.sources, self.palettes, self.variants = {}, {}, {}
        self.water_cells = {}
        self.overlay = pygame.Surface(INTERNAL_SIZE, pygame.SRCALPHA)
        self.glows, self.decorations = [], []
        self.island_details = {'back': [], 'ground': [], 'occluder': []}
        self.glow_images = {}
        self.polished_shop = (assets.image('assets/environments/balaring_harbor/enhanced/buildings/rod_shop_detail_v4.png')
                              if region == 'level_01' else None)
        self.flowers = assets.image('assets/environments/shared/decorations/vegetation/flowers.png')
        self.register(self.flowers, 'flowers.png')
        for prop in assets.json('data/catalogs/island_details.json').get(region, []):
            image = assets.image(prop['asset'])
            self.register(image, prop['asset'])
            self.island_details[prop['layer']].append((prop['x'], prop['bottom'], image))
            if 'crystal' in prop['asset'] or 'moon_flower' in prop['asset']:
                self.glows.append((prop['x'] + image.get_width() / 2,
                    prop['bottom'] - image.get_height() / 2, (154, 174, 204)))
        for prop in map_data['props']:
            path = prop['asset']
            image = assets.image(path)
            self.register(image, path)
            # Ground props are curated in island_details.json. Automatically
            # stamping boxes beside every building overlapped roots, stock and
            # the shoreline, and duplicated the explicitly placed decoration.
            top = prop['bottom'] - image.get_height()
            if '/buildings/' in path:
                panes = ([], [])
                for y in range(image.get_height()):
                    for x in range(image.get_width()):
                        r, g, b, a = image.get_at((x, y))
                        if a and g > r + 15 and b > r + 15:
                            panes[int(x >= image.get_width() / 2)].append((x, y))
                for pane in panes:
                    if pane:
                        self.glows.append((prop['x'] + sum(p[0] for p in pane) / len(pane),
                            top + sum(p[1] for p in pane) / len(pane), (238, 177, 87)))
            elif any(name in path for name in ('lantern', 'brazier', 'beacon', 'crystal')):
                cold = 'crystal' in path
                anchor=(prop['x']+image.get_width()/2,top+image.get_height()*.45) if cold else light_anchor(image,prop['x'],prop['bottom'])
                self.glows.append((*anchor,(121,184,190) if cold else (238,177,87)))
        rng = random.Random(749 + sum(map(ord, region)))
        width = map_data['world_size'][0]
        self.particles = [(rng.randrange(width), rng.randrange(60, 177), rng.random()) for _ in range(18)]
        self.flower_spots = [(p['x'] + 8, p['bottom']) for p in map_data['props']
                             if any(name in p['asset'] for name in ('grass', 'pine', 'palm', 'mangrove'))]

    def register(self, image, path):
        if image in self.sources:
            return
        self.sources[image] = path
        pixels = iter(pygame.image.tobytes(image, 'RGBA'))
        self.palettes[image] = tuple(color for color in set(zip(pixels, pixels, pixels, pixels)) if color[3])
        if self.polished_shop is not None and path.endswith('balaring_harbor/enhanced/buildings/rod_shop.png'):
            pixels = iter(pygame.image.tobytes(self.polished_shop, 'RGBA'))
            self.palettes[image] = tuple(color for color in set(zip(pixels, pixels, pixels, pixels)) if color[3])

    def register_tile(self, image, path, x, y):
        self.register(image, path)
        wet = '/water/' in path or PurePosixPath(path).name.startswith('deep_')
        for cy in range(y // 16, (y + image.get_height() + 15) // 16):
            for cx in range(x // 16, (x + image.get_width() + 15) // 16):
                self.water_cells[(cx, cy)] = wet

    def water_at(self, x, y):
        if hasattr(self,'surface_map'): return self.surface_map.water_at(x,y)
        return self.water_cells.get((int(x) // 16, int(y) // 16), False)

    def context(self, clock=None, phase='morning'):
        if self.region == 'final_boss':
            return ('abyss', 0, 4)
        if clock is None:
            return None
        first, second, amount = clock.sky_blend
        night = {'night': 1, 'sunset': .45}
        darkness = night.get(first, 0) * (1 - amount) + night.get(second, 0) * amount
        rain = strength(clock, WET)
        return clock.season, round(rain * 3), round(darkness * 4)

    def variant(self, image, context):
        if context is None:
            return image
        key = image, context
        if key in self.variants:
            return self.variants[key]
        path = self.sources[image]
        base = self.polished_shop if self.polished_shop is not None and path.endswith('balaring_harbor/enhanced/buildings/rod_shop.png') else image
        season, wet, darkness = context
        foliage = any(token in path for token in ('grass', 'pine', 'palm', 'mangrove', 'bush', 'tree_', 'flower', 'fern'))
        ground = '/tiles/' in path and any(token in path for token in ('ground_', 'top_'))
        water = '/water/' in path or PurePosixPath(path).name.startswith('deep_')
        building = '/buildings/' in path
        lamp = any(word in path for word in ('lantern','brazier','beacon'))
        result = base.copy()
        with pygame.PixelArray(result) as pixels:
            for color in self.palettes[image]:
                r, g, b, alpha = color
                rgb = (r, g, b)
                green = g > r * .98 and g > b * 1.08 and g > 55
                if green and (foliage or ground) and season != 'abyss':
                    if season == 'spring': rgb = mix(rgb, (max(0, r - 6), min(255, g + 16), b + 3), .8)
                    elif season == 'summer': rgb = mix(rgb, (max(0, r - 10), min(255, g + 5), b), .8)
                    elif season == 'autumn':
                        lum = .3 * r + .59 * g + .11 * b
                        amount = .25 if any(t in path for t in ('pine', 'palm', 'mangrove')) else .8
                        rgb = mix(rgb, (min(255, lum * 1.4), lum, lum * .52), amount)
                    elif season == 'winter':
                        rgb = mix(rgb, (180, 195, 190), .58 if self.region == 'level_04' else .3)
                elif ground and season == 'winter': rgb = mix(rgb, (139, 157, 160), .16)
                if wet and not water: rgb = tuple(round(c * (1 - wet * .055)) for c in rgb)
                if building and g > r + 15 and b > r + 15 and darkness:
                    rgb = mix(rgb, (240, 185, 94), darkness / 4)
                if lamp and r>=175 and g>=130 and r-b>=55 and darkness:
                    rgb=mix(rgb,(245,201,115),darkness/8)
                if tuple(rgb) != color[:3]:
                    pixels.replace(color, (*rgb, alpha))
        self.variants[key] = result
        return result

    def draw_details(self, surface, context, camera, layer):
        if context is None:
            return
        for x, bottom, image in self.island_details[layer]:
            if -image.get_width() < x - camera < surface.get_width():
                surface.blit(self.variant(image, context), (x - camera, bottom - image.get_height()))

    def draw_ground(self, surface, context, camera, clock):
        if context is None or self.region == 'final_boss':
            return
        season, wet, _ = context
        for x, bottom, image in self.decorations:
            if -image.get_width() < x - camera < 480:
                surface.blit(self.variant(image, context), (x - camera, bottom - image.get_height()))
        if season == 'spring':
            for x, bottom in self.flower_spots[::2]:
                if not hasattr(self,'surface_map') or self.surface_map.rooted(x,self.flowers):
                    surface.blit(self.flowers, (x - camera, bottom - self.flowers.get_height()))
        if season == 'winter' and self.region == 'level_04':
            for x in range(18, self.map['world_size'][0], 37):
                if not self.water_at(x, self.map['ground_y'] + 2):
                    pygame.draw.line(surface, (193, 207, 204), (x - camera, self.map['ground_y']), (x - camera + 8, self.map['ground_y']))
        if wet:
            for x in range(27, self.map['world_size'][0], 83):
                if not self.water_at(x, self.map['ground_y'] + 5):
                    pygame.draw.line(surface, (130, 156, 155), (x - camera, self.map['ground_y'] + 3), (x - camera + 10, self.map['ground_y'] + 3))

    def draw_water(self, surface, context, camera, seconds):
        if context is None:
            return
        _, wet, darkness = context
        self.overlay.fill((0, 0, 0, 0))
        color = (156, 196, 198, 42) if darkness else (235, 221, 173, 55)
        batched = hasattr(self,'surface_map')
        for i in range(23):
            y = self.map['ground_y'] + 12 + i * 4
            x = round(350 + math.sin(seconds * .45 + i * 1.7) * (7 + i * .7))
            length = 3 + i % 4 * 3
            tint=(*color[:3],round(color[3]*(1-wet*.18)))
            if batched:
                pygame.draw.line(self.overlay,tint,(x-length,y),(x+length,y))
            else:
                for px in range(max(0,x-length),min(480,x+length+1)):
                    if self.water_at(camera+px,y):self.overlay.set_at((px,y),tint)
        if batched:self.surface_map.clip_to_water(self.overlay,camera)
        surface.blit(self.overlay, (0, 0))

    def draw_lights(self, surface, context, camera, seconds, clock=None):
        if context is None:
            return
        season, _, darkness = context
        wind = strength(clock, WIND) if clock is not None else 0
        self.overlay.fill((0, 0, 0, 0))
        if darkness:
            for x, y, color in self.glows:
                if not -26 < x - camera < 506:
                    continue
                key = color, darkness
                if key not in self.glow_images:
                    glow = pygame.Surface((48, 48), pygame.SRCALPHA)
                    for radius, alpha in ((23, 3), (17, 6), (11, 12), (5, 25)):
                        pygame.draw.circle(glow, (*color, round(alpha * darkness / 4)), (24, 24), radius)
                    self.glow_images[key] = glow
                glow=self.glow_images[key]
                glow.set_alpha(round(240+15*math.sin(seconds*2.7+x)))
                self.overlay.blit(glow, (round(x - camera) - 24, round(y) - 24))
        for x, y, offset in self.particles:
            if season == 'autumn':
                px = (x + seconds * (6 + offset * 5) + math.sin(seconds * .5 + offset * 9) * wind * 6) % self.map['world_size'][0] - camera
                py = 65 + (y + seconds * (4 + offset * 3)) % 110
                pygame.draw.rect(self.overlay, (191, 139, 78, 180), (round(px), round(py), 2, 1))
            elif season == 'spring' and self.region in ('level_01', 'level_03'):
                px = (x + seconds * 3 + math.sin(seconds * .5 + offset * 9) * wind * 5) % self.map['world_size'][0] - camera
                py = 85 + (y + seconds * 2) % 85
                pygame.draw.rect(self.overlay, (231, 202, 177, 125), (round(px), round(py), 1, 1))
            elif darkness and (season == 'abyss' or self.region in ('level_01', 'level_03', 'level_04')):
                if math.sin(seconds * 1.3 + offset * 20) > .5:
                    px = x - camera + math.sin(seconds * .4 + offset) * 5
                    color = (117, 187, 195, 130) if season == 'abyss' else (207, 209, 125, 135)
                    pygame.draw.rect(self.overlay, color, (round(px), round(y + math.sin(seconds * .6) * 3), 1, 1))
        surface.blit(self.overlay, (0, 0))
