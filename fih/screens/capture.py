"""Skippable trophy animation and independently optional boss notification."""
import math
import pygame

from fih.core.state import State
from fih.ui.widgets import Menu, MenuItem, panel


class BossCaptureState(State):
    ANIMATION_SECONDS = 1.8
    pausable = True

    def __init__(self, app, harbor, boss_id, frames, on_complete):
        super().__init__(app)
        self.harbor, self.boss_id, self.on_complete = harbor, boss_id, on_complete
        self.animate = app.display_settings.boss_animations
        self.show_popup = app.display_settings.boss_notifications
        self.elapsed = 0 if self.animate else self.ANIMATION_SECONDS
        self.done = False
        self.frames = []
        for frame in frames:
            scale = min(1, 112/frame.get_width(), 76/frame.get_height())
            self.frames.append(pygame.transform.scale(frame,
                (max(1, round(frame.get_width()*scale)), max(1, round(frame.get_height()*scale)))))
        self.menu = Menu(app, [MenuItem('Continue', self.finish)], 166, 211, 148, 24)

    def finish(self):
        if self.done or self.app.states.current is not self:
            return
        self.done = True
        self.app.states.pop()
        self.on_complete()

    def update(self, dt):
        self.elapsed += dt
        if self.elapsed >= self.ANIMATION_SECONDS and not self.show_popup:
            self.finish()

    def handle_event(self, event):
        if event.type == pygame.KEYDOWN and event.key in (pygame.K_RETURN, pygame.K_SPACE, pygame.K_ESCAPE):
            if self.elapsed < self.ANIMATION_SECONDS:
                self.elapsed = self.ANIMATION_SECONDS
                if not self.show_popup:
                    self.finish()
            else:
                self.finish()
        elif self.elapsed >= self.ANIMATION_SECONDS:
            self.menu.handle_event(event)

    def draw(self, surface):
        self.app.world.draw(surface, self.elapsed, self.harbor.camera, self.harbor.player,
                            phase=self.harbor.scene_phase, clock=self.harbor.environment_clock)
        surface.blit(self.app.ui.shade, (0, 0))
        ui = self.app.ui
        ready = self.elapsed >= self.ANIMATION_SECONDS
        if ready and self.show_popup:
            panel(surface, (43, 24, 394, 222))
            ui.label(surface, 'Legendary caught!', (240, 44), ui.heading, center=True)
            ui.label(surface, self.app.data.bosses[self.boss_id]['name'], (240, 68), ui.body, center=True, width=352)
        amount = min(1, self.elapsed/self.ANIMATION_SECONDS)
        center = (240, round(118 + 140*(1-amount)**3))
        if self.animate and not ready:
            for index in range(16):
                angle = index*math.tau/16 + self.elapsed*.7
                radius = 22 + amount*38
                point = (round(center[0]+math.cos(angle)*radius), round(center[1]+math.sin(angle)*radius*.65))
                pygame.draw.rect(surface, (239,185,78), (*point, 2, 2))
        frame = self.frames[int(self.elapsed*5) % len(self.frames) if self.animate and not ready else 0]
        surface.blit(frame, frame.get_rect(center=center))
        if ready and self.show_popup:
            region = self.app.data.fish[self.boss_id]['level_id']
            ui.label(surface, 'Caught at ' + self.app.data.levels[region]['name'], (240, 172), ui.small,
                     center=True, width=352)
            count = self.app.progress.discoveries[self.boss_id]
            ui.label(surface, f'Trophy saved | {count} caught', (240, 190), ui.small, center=True)
            self.menu.draw(surface)
