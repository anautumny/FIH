"""Two characters share the same mechanics; selection creates the first save."""
import pygame

from fih.core.save import Progress
from fih.core.state import State
from fih.ui.widgets import button, panel, slot


class CharacterSelectState(State):
    def __init__(self, app):
        super().__init__(app)
        self.selected = 0
        self.elapsed = 0.0
        self.cards = [pygame.Rect(91, 76, 132, 112), pygame.Rect(257, 76, 132, 112)]
        self.start_button = pygame.Rect(151, 202, 178, 24)
        self.characters = ("boy", "girl")
        self.portraits = [app.assets.image(f"assets/characters/{who}/portrait.png", (64, 64))
                          for who in self.characters]

    def start(self):
        from fih.screens.harbor import HarborState
        from fih.screens.overlays import SaveErrorState
        progress = Progress(character=self.characters[self.selected])
        if not self.app.saves.save(progress):
            self.app.states.push(SaveErrorState(self.app))
            return
        self.app.progress = progress
        self.app.audio.play_sfx("confirm")
        self.app.states.replace(HarborState(self.app,start_empty_handed=True))

    def handle_event(self, event):
        if event.type == pygame.KEYDOWN:
            if event.key in (pygame.K_LEFT, pygame.K_RIGHT, pygame.K_a, pygame.K_d):
                self.selected = 1 - self.selected
                self.app.audio.play_sfx("select")
            elif event.key in (pygame.K_RETURN, pygame.K_KP_ENTER):
                self.start()
            elif event.key == pygame.K_ESCAPE:
                from fih.screens.main_menu import MainMenuState
                self.app.states.replace(MainMenuState(self.app))
        elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            pos = self.app.logical_mouse(event.pos)
            if pos is not None:
                for index, rect in enumerate(self.cards):
                    if rect.collidepoint(pos):
                        self.selected = index
                        self.app.audio.play_sfx("select")
                if self.start_button.collidepoint(pos):
                    self.start()

    def update(self, dt):
        self.elapsed += dt

    def draw(self, surface):
        self.app.menu_background.draw(surface, self.elapsed)
        surface.blit(self.app.ui.shade, (0, 0))
        panel(surface, (58, 20, 364, 230))
        ui = self.app.ui
        ui.label(surface, "Choose your angler", (240, 42), ui.heading, center=True)
        ui.label(surface, "Same adventure. Same abilities.", (240, 61), ui.small, center=True)
        for index, rect in enumerate(self.cards):
            slot(surface, rect, selected=index == self.selected)
            surface.blit(self.portraits[index], self.portraits[index].get_rect(center=(rect.centerx, 120)))
            ui.label(surface, self.characters[index].title(), (rect.centerx, 168), center=True)
        button(surface, self.start_button, "Enter Balaring Harbor", selected=True, font=ui.body)
        ui.label(surface, "Left / Right: choose   Enter: begin   Esc: back", (240, 238), ui.small, center=True)
