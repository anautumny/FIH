"""Player-facing audio, display and independently saved capture preferences."""
import pygame

from fih.core.state import State
from fih.ui.widgets import Menu, MenuItem, panel


class SettingsState(State):
    transparent = True

    def __init__(self, app):
        super().__init__(app)
        self.menu = Menu(app, [MenuItem('Sound', self.sound), MenuItem('Display', self.display),
            MenuItem('', lambda: self.toggle('boss_animations')),
            MenuItem('', lambda: self.toggle('boss_notifications')),
            MenuItem('Back', app.states.pop)], 96, 67, 288, 25, 7)
        self.refresh()

    def refresh(self):
        prefs = self.app.display_settings
        self.menu.items[2].label = 'Boss animation: ' + ('On' if prefs.boss_animations else 'Off')
        self.menu.items[3].label = 'Boss pop-up: ' + ('On' if prefs.boss_notifications else 'Off')

    def toggle(self, key):
        prefs = self.app.display_settings
        setattr(prefs, key, not getattr(prefs, key))
        prefs.save(self.app.fullscreen)
        self.refresh()

    def sound(self):
        from fih.screens.overlays import SoundState
        self.app.states.push(SoundState(self.app))

    def display(self):
        from fih.screens.overlays import DisplayState
        self.app.states.push(DisplayState(self.app))

    def handle_event(self, event):
        if event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
            self.app.states.pop()
        else:
            self.menu.handle_event(event)

    def draw(self, surface):
        surface.blit(self.app.ui.shade, (0, 0))
        panel(surface, (54, 22, 372, 228))
        self.app.ui.label(surface, 'Settings', (240, 44), self.app.ui.heading, center=True)
        self.menu.draw(surface)
        self.app.ui.label(surface, self.app.display_settings.error, (240, 237),
                          self.app.ui.small, center=True, width=344)
