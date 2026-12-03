"""Secret text entry; the adventure stays paused until the overlay closes."""
import pygame

from ..cheats import apply_code
from ..state import State
from ..ui import ScrollText, panel


class CheatState(State):
    transparent = True

    def __init__(self, app):
        super().__init__(app)
        self.code = ''
        self.notice = 'Codes change and save this adventure.'

    def enter(self):
        pygame.key.start_text_input()

    def exit(self):
        pygame.key.stop_text_input()

    def resume(self):
        pygame.key.start_text_input()

    def suspend(self):
        pygame.key.stop_text_input()

    def handle_event(self, event):
        if event.type == pygame.TEXTINPUT:
            self.code = (self.code + ''.join(c for c in event.text.upper()
                                            if c.isascii() and c.isalnum()))[:24]
        elif event.type == pygame.KEYDOWN:
            if event.key == pygame.K_ESCAPE:
                self.app.states.pop()
            elif event.key == pygame.K_BACKSPACE:
                self.code = self.code[:-1]
            elif event.key in (pygame.K_RETURN, pygame.K_KP_ENTER):
                try:
                    apply_code(self.app, self.code)
                except ValueError as exc:
                    self.notice = str(exc)

    def draw(self, surface):
        ui = self.app.ui
        surface.blit(ui.shade, (0, 0))
        panel(surface, (58, 51, 364, 169))
        ui.label(surface, 'Enter code', (240, 76), ui.heading, center=True)
        panel(surface, (82, 97, 316, 32))
        ui.label(surface, self.code + '_', (94, 105), ui.body, width=292)
        ScrollText(self.notice, (82, 143, 316, 36), ui.small).draw(surface)
        ui.label(surface, 'Enter: apply   Esc: close', (240, 198), ui.small, center=True)
