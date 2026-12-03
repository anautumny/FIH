"""Original V3 regional maps, explicit render layers and cached animations."""
from __future__ import annotations

from fih.core.config import INTERNAL_SIZE
from fih.world.player import Player  # Keep existing imports compatible.


class HarborWorld:
    """Render NPCs behind shop counters, with the player on the walkway in front."""
    def __init__(self, assets, level_id="level_01"):
        registry = {level["id"]: level for level in assets.json('data/catalogs/levels.json')}
        self.map = assets.json(registry[level_id]["map"])
        from fih.world.scenery import SceneryArt
        self.art = SceneryArt(assets, self.map, level_id)
        self.sky = assets.image(self.map["sky"]["morning"])
        self.skies = {phase: assets.image(path) for phase, path in self.map["sky"].items()}
        import pygame
        self.tints = {}
        for phase, color in (("sunset", (111, 55, 38, 22)), ("night", (18, 26, 55, 55))):
            tint = pygame.Surface(INTERNAL_SIZE, pygame.SRCALPHA)
            tint.fill(color)
            self.tints[phase] = tint
        self.tiles = []
        for tile in self.map["tiles"]:
            frames = (assets.animation(tile["asset"]) if tile["animated"]
                      else (assets.image(tile["asset"]),))
            self.tiles.append((tile["x"], tile["y"], frames))
            self.art.register_tile(frames[0], tile['asset'], tile['x'], tile['y'])
            for frame in frames[1:]: self.art.register(frame, tile['asset'])
        self.props = {layer: [(p["x"], p["bottom"], assets.image(p["asset"]))
                              for p in self.map["props"] if p["layer"] == layer]
                      for layer in ("landscape", "back", "front", "occluder")}
        self.npcs = [(npc, assets.animation(f"assets/npcs/{npc['id']}/idle"))
                     for npc in self.map["npcs"]]
        timing = assets.json('data/manifests/character_manifest.json')["animation"]["idle"]
        self.idle_cycle = timing["cycle_seconds"]
        self.blink_duration = timing["blink_seconds"]
        from fih.world.environment import WeatherRenderer
        self.weather_renderer = WeatherRenderer()
        self._sky_key = None
        self._mixed_sky = self.sky
        self._mixed_light = None
        from fih.world.depth import EnvironmentDepth
        self.depth = EnvironmentDepth(assets, self.map, self.art, level_id)

    def clock_background(self, clock):
        first, second, amount = clock.sky_blend
        blend = round(amount * 64)
        key = (first, second, blend)
        if key != self._sky_key:
            import pygame
            ratio = blend / 64
            if first == second or blend == 0:
                self._mixed_sky = self.skies[first]
            elif blend == 64:
                self._mixed_sky = self.skies[second]
            else:
                self._mixed_sky = self.skies[first].copy()
                layer = self.skies[second].copy()
                layer.set_alpha(round(ratio * 255))
                self._mixed_sky.blit(layer, (0, 0))
            colors = {'night': (18, 26, 55, 55), 'sunset': (111, 55, 38, 22)}
            a, b = colors.get(first, (0, 0, 0, 0)), colors.get(second, (0, 0, 0, 0))
            color = tuple(round(x + (y - x) * ratio) for x, y in zip(a, b))
            self._mixed_light = None
            if color[3]:
                self._mixed_light = pygame.Surface(INTERNAL_SIZE, pygame.SRCALPHA)
                self._mixed_light.fill(color)
            self._sky_key = key
        return self._mixed_sky, self._mixed_light

    def camera_for(self, x):
        return round(max(0, min(self.map["world_size"][0] - INTERNAL_SIZE[0],
                                x - INTERNAL_SIZE[0] / 2)))

    def draw(self, surface, elapsed, camera=0, player=None, phase="morning", clock=None):
        context = self.art.context(clock, phase)
        seconds = clock.effect_seconds if clock is not None else elapsed
        if clock is not None:
            sky, light = self.clock_background(clock)
        else:
            phase = {'predawn': 'night', 'day': 'afternoon'}.get(phase, phase)
            sky, light = self.skies[phase], self.tints.get(phase)
        if self.depth.enabled:
            background_phase = {'predawn': 'night', 'day': 'afternoon'}.get(phase, phase)
            self.depth.background.draw(surface,camera,background_phase,seconds,clock)
        else: surface.blit(sky, (0, 0))
        self._draw_props(surface, "landscape", camera, context, seconds)
        for x, y, frames in self.tiles:
            image = frames[int(seconds * 3) % len(frames)]
            if -image.get_width() < x - camera < surface.get_width():
                image = self.art.variant(image, context)
                surface.blit(image, (x - camera, y))
        self.depth.draw_terrain(surface,camera,context)
        if context is not None: self.art.draw_water(surface, context, camera, seconds)
        self.depth.draw_life(surface,camera,seconds,context)
        self.depth.draw_reflections(surface,camera,seconds,context)
        self.art.draw_details(surface, context, camera, 'back')
        self._draw_props(surface, "back", camera, context, seconds)
        self.art.draw_details(surface, context, camera, 'ground')
        if context is not None: self.art.draw_ground(surface, context, camera, clock)
        self.depth.draw_boats(surface,camera,seconds,context)
        for offset, (npc, frames) in enumerate(self.npcs):
            blinking = ((seconds + offset * 0.6) % self.idle_cycle
                        >= self.idle_cycle - self.blink_duration)
            image = frames[int(blinking)]
            surface.blit(image, (npc["x"] - camera - 16, npc["y"] - 32))
        self._draw_props(surface, "front", camera, context, seconds)
        # Counters belong behind the near walk lane; explicitly near props
        # (trunks, lamps, boulders) must occlude actors rather than draw beneath.
        if player is not None:
            player.draw(surface, camera)
        self._draw_props(surface, "occluder", camera, context, seconds)
        self.art.draw_details(surface, context, camera, 'occluder')
        self.depth.draw_foreground(surface,camera,seconds,context)
        if light is not None:
            surface.blit(light, (0, 0))
        if context is not None: self.art.draw_lights(surface, context, camera, seconds, clock)
        self.depth.draw_reflections(surface,camera,seconds,context,lights=True)
        if clock is not None:
            self.weather_renderer.draw(surface, clock, water_at=self.art.water_at, camera=camera)

    def _draw_props(self, surface, layer, camera, context=None, seconds=0):
        for x, bottom, image in self.props[layer]:
            if x - camera < surface.get_width() and x - camera + image.get_width() > 0:
                if self.depth.enabled and (x,bottom,image) in self.depth.skip: continue
                image = self.depth.animated(image,x,seconds,context)
                surface.blit(image, (x - camera, bottom - image.get_height()))

    def nearest_npc(self, x, distance=28):
        npc = min(self.map["npcs"], key=lambda n: abs(n["x"] - x), default=None)
        return npc if npc and abs(npc["x"] - x) <= distance else None

    def fishing_zone(self, x):
        return next((z for z in self.map["fishing_zones"] if z["x_min"] <= x <= z["x_max"]), None)
