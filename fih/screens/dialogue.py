"""NPC dialogue uses existing portraits, wrapped content and optional scrolling."""
import pygame

from fih.ui.widgets import Menu, MenuItem, ScrollText, panel, slot
from fih.screens.overlays import MessageState


class DialogueState(MessageState):
    def __init__(self, app, npc_id, title, message):
        super().__init__(app, title, message)
        self.portrait = app.assets.image(f"assets/npcs/{npc_id}/portrait.png")
        self.content = ScrollText(message, (126, 72, 286, 104), app.ui.body)
        if npc_id in ("rod_merchant", "fish_merchant"):
            choices = ([MenuItem("Rod shop", lambda: self.shop("rods")), MenuItem("Bait shop", lambda: self.shop("bait"))]
                       if npc_id == "rod_merchant" else [MenuItem("Sell fish", lambda: self.shop("sell"))])
            choices.append(MenuItem("Back", app.states.pop))
            self.menu = Menu(app, choices, 64, 198, 108, 26)
            for index, rect in enumerate(self.menu.rects):
                rect.topleft = (64 + index * 122, 198)

    def shop(self, mode):
        from fih.screens.economy import EconomyState
        self.app.states.push(EconomyState(self.app, mode))

    def handle_event(self, event):
        if event.type == pygame.KEYDOWN and event.key in (pygame.K_LEFT, pygame.K_RIGHT):
            self.menu.move(-1 if event.key == pygame.K_LEFT else 1)
        elif event.type == pygame.MOUSEWHEEL:
            self.content.scroll(-event.y * 3)
        elif event.type == pygame.KEYDOWN and event.key in (
                pygame.K_UP, pygame.K_DOWN, pygame.K_PAGEUP, pygame.K_PAGEDOWN,
                pygame.K_HOME, pygame.K_END):
            rows = {pygame.K_UP: -1, pygame.K_DOWN: 1,
                    pygame.K_PAGEUP: -self.content.visible_rows,
                    pygame.K_PAGEDOWN: self.content.visible_rows,
                    pygame.K_HOME: -self.content.max_offset,
                    pygame.K_END: self.content.max_offset}
            self.content.scroll(rows[event.key])
        else:
            super().handle_event(event)

    def draw(self, surface):
        ui = self.app.ui
        surface.blit(ui.shade, (0, 0))
        panel(surface, (42, 25, 396, 220))
        ui.label(surface, self.title, (240, 48), ui.heading, center=True, width=364)
        slot(surface, (62, 72, 48, 48))
        surface.blit(self.portrait, self.portrait.get_rect(center=(86, 96)))
        self.content.draw(surface)
        if self.content.max_offset:
            ui.label(surface, "Scroll: wheel or Up/Down", (126, 180), ui.small, width=286)
        self.menu.draw(surface)
        if len(self.menu.items) > 1:
            ui.label(surface, "Choose a button or use Left/Right + Enter", (240, 234), ui.small, center=True, width=364)
