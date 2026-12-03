"""Island route map, with the player's current location and saved travel locks."""
import math
import pygame

from fih.core.state import State
from fih.ui.widgets import button, panel, wrap_lines, CREAM
from fih.ui.navigation import move_selection


class SeaChartState(State):
    transparent = True
    MAP_RECT = pygame.Rect(16, 55, 448, 159)
    CENTERS = ((92, 89), (240, 89), (388, 89), (388, 169), (240, 169), (92, 169))
    ISLAND_ART = ('balaring', 'coral', 'moonlight', 'crystal', 'forgotten', 'abyss')

    def __init__(self, app, progress=None, on_select=None, notice=None):
        super().__init__(app)
        self.progress = progress if progress is not None else app.progress
        self.on_select = on_select
        self.levels = list(app.data.levels.values())
        self.selected = list(app.data.levels).index(self.progress.current_region)
        self.rects = [pygame.Rect(0, 0, 80, 56) for _ in self.levels]
        for rect, center in zip(self.rects, self.CENTERS): rect.center = center
        self.elapsed = 0.0
        self.marker_frames = app.assets.animation(f'assets/characters/{self.progress.character}/idle')
        generic = app.assets.image('assets/ui/level_select/balaring.png', (80, 56))
        self.hidden_island = pygame.mask.from_surface(generic).to_surface(
            setcolor=(55, 80, 91), unsetcolor=(0, 0, 0, 0))
        self.island_images = {region['id']: app.assets.image(f'assets/ui/level_select/{art}.png', (80, 56))
            for region, art in zip(self.levels, self.ISLAND_ART) if region['id'] in self.progress.unlocked_regions}
        question = app.assets.image('assets/ui/icons/question.png')
        self.question = pygame.mask.from_surface(question).to_surface(setcolor=CREAM, unsetcolor=(0, 0, 0, 0))
        self.ocean = pygame.Surface(self.MAP_RECT.size).convert()
        tile = app.assets.image('assets/environments/shared/water/deep/00.png')
        for y in range(0, self.ocean.get_height(), tile.get_height()):
            for x in range(0, self.ocean.get_width(), tile.get_width()): self.ocean.blit(tile, (x, y))
        self.notice = notice or "Complete each regional index to unlock the next shore."
        self.back_rect = pygame.Rect(163, 244, 154, 20)

    @property
    def current_index(self):
        return next(i for i, region in enumerate(self.levels) if region['id'] == self.progress.current_region)

    @property
    def marker_rect(self):
        return self.marker_frames[0].get_rect(midbottom=self.CENTERS[self.current_index])

    def island_label(self, index):
        region = self.levels[index]
        return region['name'] if region['id'] in self.progress.unlocked_regions else '???'

    def update(self, dt):
        self.elapsed += max(0.0, dt)

    def confirm(self):
        region = self.levels[self.selected]
        if region["id"] not in self.progress.unlocked_regions:
            self.notice = "Locked: complete the previous island's index."
            self.app.audio.play_sfx("locked")
        elif self.on_select is not None:
            try:
                self.on_select(region['id'])
                self.app.audio.play_sfx('confirm')
            except ValueError as exc:
                self.notice = str(exc)
        elif region["id"] == self.progress.current_region:
            self.app.audio.play_sfx("confirm")
            self.app.states.pop()
        else:
            try:
                self.app.travel(region["id"])
                self.app.audio.play_sfx("confirm")
            except ValueError as exc:
                self.notice = str(exc)

    def handle_event(self, event):
        if event.type == pygame.KEYDOWN:
            if event.key in (pygame.K_ESCAPE, pygame.K_m):
                self.app.states.pop()
            elif event.key in (pygame.K_LEFT, pygame.K_UP):
                self.selected = move_selection(self.selected, -1, 6)
                self.app.audio.play_sfx("select")
            elif event.key in (pygame.K_RIGHT, pygame.K_DOWN):
                self.selected = move_selection(self.selected, 1, 6)
                self.app.audio.play_sfx("select")
            elif event.key in (pygame.K_RETURN, pygame.K_KP_ENTER):
                self.confirm()
        elif event.type in (pygame.MOUSEMOTION, pygame.MOUSEBUTTONDOWN):
            pos = self.app.logical_mouse(event.pos)
            if pos:
                if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1 and self.back_rect.collidepoint(pos):
                    self.app.states.pop()
                    return
                for index, rect in enumerate(self.rects):
                    if rect.collidepoint(pos):
                        self.selected = index
                        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1: self.confirm()
                        break

    def draw_routes(self, surface):
        for index, (start, end) in enumerate(zip(self.CENTERS, self.CENTERS[1:])):
            unlocked = self.levels[index + 1]['id'] in self.progress.unlocked_regions
            color = (227, 190, 137) if unlocked else (107, 144, 153)
            points = (start, (446, start[1]), (446, end[1]), end) if index == 2 else (start, end)
            for a, b in zip(points, points[1:]):
                length = math.hypot(b[0] - a[0], b[1] - a[1])
                for distance in range(0, math.ceil(length), 8):
                    fraction = distance / max(1, length)
                    x = round(a[0] + (b[0] - a[0]) * fraction)
                    y = round(a[1] + (b[1] - a[1]) * fraction)
                    pygame.draw.rect(surface, color, (x - 1, y - 1, 2, 2))

    def draw(self, surface):
        ui = self.app.ui
        surface.blit(ui.shade, (0, 0))
        panel(surface, (8, 4, 464, 264))
        ui.label(surface, "Select island", (240, 24), ui.heading, center=True)
        current_name = self.levels[self.current_index]['name']
        ui.label(surface, 'Current: ' + current_name, (240, 45), ui.small, center=True)
        surface.blit(self.ocean, self.MAP_RECT)
        pygame.draw.rect(surface, (69, 51, 46), self.MAP_RECT, 1)
        self.draw_routes(surface)
        for index, region in enumerate(self.levels):
            rect = self.rects[index]
            locked = region["id"] not in self.progress.unlocked_regions
            if self.selected == index:
                pygame.draw.ellipse(surface, (245, 199, 95), rect.inflate(10, 4), 2)
            surface.blit(self.hidden_island if locked else self.island_images[region['id']], rect)
            if locked: surface.blit(self.question, self.question.get_rect(center=rect.center))
            ui.outlined_label(surface, self.island_label(index), (rect.centerx, rect.bottom + 10), ui.small,
                              center=True, color=(245, 199, 95) if self.selected == index else CREAM)
        blinking = self.elapsed % 2 >= 1.87
        surface.blit(self.marker_frames[int(blinking)], self.marker_rect)
        if len(wrap_lines(self.notice, ui.small, 432)) > 1:
            ui.paragraph(surface, self.notice, (24, 214, 432, 26), ui.small)
        else:
            ui.label(surface, self.notice, (24, 215), ui.small, width=432)
            ui.label(surface, 'Arrows: choose   Enter / click island: travel', (240, 235), ui.prompt, center=True)
        button(surface, self.back_rect, "Back / Esc", font=ui.body)
