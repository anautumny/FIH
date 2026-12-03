"""Player movement and cached, manifest-driven character animation.

World coordinates identify the feet. A pose's canvas may change in the fishing
phase, so rendering uses a foot anchor rather than a fixed top-left position.
"""
from __future__ import annotations

import pygame
import math
from fih.world.motion import ease, mix_angle, cast_angle


class Player:
    SPEED = 85.0

    def __init__(self, assets, character, x, feet_y):
        self.assets = assets
        self.held_rod_id = None
        self.held_rods = {}
        self.held_fish_id = None
        self.held_fish = {}
        self.character = character
        self.x = float(x)
        self.feet_y = feet_y
        self.facing = 1
        self.direction = 0
        self.elapsed = 0.0
        self.walk_time = 0.0
        self.action = None
        self.action_time = 0.0
        self.rod_visual = None
        self.fishing_visual = None
        self.fishing_cast_seconds = 3/8
        self.reeling_time = 0.0
        self.reeling_ready = True
        self.reel_pull = 0.0
        self.reel_tension = 0.0
        self._entry_angle = 0.0
        self._pose_started = -1000.0
        self._item_started = -1000.0
        self.fishing_manifest = assets.json('data/manifests/fishing_manifest.json')
        manifest = assets.json('data/manifests/character_manifest.json')
        timing = manifest["animation"]
        self.anchor = tuple(manifest["assets"][f"assets/characters/{character}/idle/00.png"]["anchor"])
        self.idle_cycle = timing["idle"]["cycle_seconds"]
        self.blink_duration = timing["idle"]["blink_seconds"]
        self.walk_fps = timing["walk"]["fps"]
        self.frames = {(pose, facing): assets.animation(
            f"assets/characters/{character}/{pose}", flip_x=facing < 0)
            for pose in ("idle", "walk") for facing in (-1, 1)}
        for pose in ("casting", "waiting", "reeling", "catch_success", "catch_failed"):
            for facing in (-1, 1):
                self.frames[(pose, facing)] = assets.animation(f"assets/fishing/{character}/{pose}", flip_x=facing < 0)

    @property
    def pose(self):
        if self.action:
            return self.action
        return "walk" if self.direction else "idle"

    @property
    def frame_index(self):
        if self.action:
            clip = self.fishing_manifest["animations"][f"{self.character}/{self.action}"]
            if self.action=='reeling':
                return 0 if self.reeling_ready else (0,1,0,2)[int(self.reeling_time*clip['fps'])%4]
            index = int(self.action_time * clip["fps"])
            return index % len(clip["frames"]) if clip["loop"] else min(index, len(clip["frames"]) - 1)
        if self.direction:
            return int(self.walk_time * self.walk_fps) % len(self.frames[("walk", self.facing)])
        return int(self.elapsed % self.idle_cycle >= self.idle_cycle - self.blink_duration)

    @property
    def sprite(self):
        return self.frames[(self.pose, self.facing)][self.frame_index]

    def update(self, dt, direction, bounds):
        dt = max(0.0, dt)
        direction = (direction > 0) - (direction < 0)
        self.elapsed += dt
        previous = self.x
        self.x = max(bounds[0], min(bounds[1], self.x + direction * self.SPEED * dt))
        self.direction = direction if self.x != previous else 0
        if direction:
            self.facing = direction
        self.walk_time = self.walk_time + abs(self.x-previous)/self.SPEED if self.direction else 0.0

    def stop(self):
        """Return to idle immediately when a menu suspends the world."""
        self.direction = 0
        self.walk_time = 0.0

    def set_action(self, action):
        if action != self.action:
            previous=self.fishing_sample()[1] if self.action and self.fishing_visual else self.held_angle()
            self._entry_angle=previous
            self._pose_started=self.elapsed
            self.action, self.action_time = action, 0.0
            if action=='reeling':
                self.reeling_ready=True;self.reeling_time=0.0
                self.reel_pull=self.reel_tension=0.0

    def held_angle(self):
        phase=self.walk_time*self.walk_fps*math.tau/4
        sway=math.sin(phase)*3.5 if self.direction else math.sin(self.elapsed*1.8)*1.8
        settle=12*(1-ease((self.elapsed-self._item_started)/.2))
        angle=sway+settle
        return mix_angle(self._entry_angle,angle,ease((self.elapsed-self._pose_started)/.2)) if self.action is None else angle

    def fishing_sample(self,action=None,time=None):
        action=action or self.action
        time=self.action_time if time is None else time
        clip=self.fishing_manifest['animations'][f'{self.character}/{action}']
        frames=clip['frames'];visual=self.fishing_visual
        if action=='reeling':
            phase=0.0 if self.reeling_ready else self.reeling_time*clip['fps']
            sequence=(0,1,0,2);index=sequence[int(phase)%4];following=sequence[(int(phase)+1)%4]
        else:
            phase=max(0,time)*clip['fps'];index=int(phase)
            index=index%len(frames) if clip['loop'] else min(index,len(frames)-1)
            following=(index+1)%len(frames) if clip['loop'] else min(index+1,len(frames)-1)
        hand=tuple(frames[index]['hand'])
        if action=='casting':
            rest=self.fishing_manifest['animations'][f'{self.character}/waiting']['frames'][0]
            angle=cast_angle(time/self.fishing_cast_seconds,self._entry_angle,
                visual.angle_for(frames[0]),visual.angle_for(frames[-1]),visual.angle_for(rest))
        else:
            angle=mix_angle(visual.angle_for(frames[index]),visual.angle_for(frames[following]),ease(phase%1))
            if action=='reeling' and not self.reeling_ready:
                angle+=self.reel_pull*2+math.sin(self.reeling_time*7)*self.reel_tension*2
            angle=mix_angle(self._entry_angle,angle,ease(time/.12))
        return hand,angle

    def fishing_attachment(self,camera=0,*,action=None,time=None):
        hand,angle=self.fishing_sample(action,time)
        hand=pygame.Vector2(hand)
        if self.facing<0:hand.x=47-hand.x
        origin=(round(self.x)-camera-self.fishing_manifest['foot_anchor'][0],
                self.feet_y-self.fishing_manifest['foot_anchor'][1])
        return self.fishing_visual.attachment(hand+origin,angle,self.facing)

    def reeling_feedback(self,reel,held,dt):
        self.reeling_time=reel.elapsed
        self.reeling_ready=reel.ready_remaining>0
        amount=1-math.exp(-12*max(0,dt))
        pull=0 if self.reeling_ready else -1 if held else .5
        tension=0 if self.reeling_ready else .35 if reel.inside else 1.0
        self.reel_pull+=(pull-self.reel_pull)*amount
        self.reel_tension+=(tension-self.reel_tension)*amount

    def animate(self, dt):
        self.elapsed += dt
        self.action_time += dt

    def screen_rect(self, camera=0):
        anchor = self.fishing_manifest["foot_anchor"] if self.action else self.anchor
        return pygame.Rect(round(self.x) - camera - anchor[0],
                           self.feet_y - anchor[1], *self.sprite.get_size())

    def draw(self, surface, camera):
        rect = self.screen_rect(camera)
        surface.blit(self.sprite, rect)
        if self.action is not None and self.fishing_visual is not None:
            image,position,tip=self.fishing_attachment(camera)
            surface.blit(image,position)
        elif self.held_rod_id is not None and self.action is None:
            bob=round(math.sin(self.walk_time*self.walk_fps*math.tau/4)*.8 if self.direction else math.sin(self.elapsed*1.5)*.6)
            hand = pygame.Vector2(22 if self.facing > 0 else 9, 23 + bob) + rect.topleft
            image,position,tip=self.rod_visual.attachment(hand,self.held_angle(),self.facing)
            surface.blit(image,position)
        elif self.held_fish_id is not None and self.action is None:
            image=self.held_fish[(self.held_fish_id,self.facing)]
            bob=round(math.sin(self.walk_time*self.walk_fps*math.tau/4)*.8 if self.direction else math.sin(self.elapsed*1.5)*.6)
            bob+=round(3*(1-ease((self.elapsed-self._item_started)/.16)))
            hand=pygame.Vector2(22 if self.facing>0 else 9,23+bob)+rect.topleft
            surface.blit(image,image.get_rect(center=(round(hand.x+self.facing*7),round(hand.y))))

    def set_held_rod(self, rod):
        if self.held_rod_id!=(rod['id'] if rod else None):self._item_started=self.elapsed
        self.held_rod_id = rod['id'] if rod else None
        self.rod_visual=self.assets.rod_visual(rod) if rod else None
        if rod and (rod['id'], 1) not in self.held_rods:
            image = self.assets.image(rod['sprite'])
            grip = pygame.Vector2(rod['grip_px'])
            self.held_rods[(rod['id'], 1)] = image, grip
            self.held_rods[(rod['id'], -1)] = self.assets.image(rod['sprite'], flip_x=True), pygame.Vector2(image.get_width() - 1 - grip.x, grip.y)

    def set_held_fish(self, fish):
        if self.held_fish_id!=(fish['id'] if fish else None):self._item_started=self.elapsed
        self.held_fish_id=fish['id'] if fish else None
        if fish and (fish['id'],1) not in self.held_fish:
            image=self.assets.icon(fish['sprite'],(24,14))
            self.held_fish[(fish['id'],1)]=image
            self.held_fish[(fish['id'],-1)]=pygame.transform.flip(image,True,False)
