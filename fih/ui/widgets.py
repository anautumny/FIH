"""Dynamic text and navigation on top of the existing pixel-art UI components."""
from __future__ import annotations

from dataclasses import dataclass

import pygame
from fih.ui.components import button, panel, slot, text
from fih.ui.navigation import move_selection

INK = (52, 37, 31)
CREAM = (245, 230, 204)


def wrap_lines(label, font, width):
    """Wrap all content without dropping long single words or explicit newlines."""
    if width <= 0:
        return []
    lines = []
    for paragraph in str(label).split("\n"):
        line = ""
        for word in paragraph.split():
            while font.size(word)[0] > width:
                if line:
                    lines.append(line)
                    line = ""
                count = 1
                while count < len(word) and font.size(word[:count + 1])[0] <= width:
                    count += 1
                lines.append(word[:count])
                word = word[count:]
            trial = (line + " " + word).strip()
            if line and font.size(trial)[0] > width:
                lines.append(line)
                line = word
            else:
                line = trial
        lines.append(line)
    return lines


class ScrollText:
    """Static wrapped text with cached line surfaces and bounded scrolling."""
    def __init__(self, label, rect, font, color=INK):
        self.rect = pygame.Rect(rect)
        self.line_height = font.get_linesize() + 2
        self.visible_rows = max(1, 1 + (self.rect.height - font.get_height()) // self.line_height)
        self.lines = wrap_lines(label, font, self.rect.width)
        self.images = tuple(font.render(line, False, color) for line in self.lines)
        self.offset = 0

    @property
    def max_offset(self):
        return max(0, len(self.lines) - self.visible_rows)

    def scroll(self, rows):
        self.offset = max(0, min(self.max_offset, self.offset + rows))

    @property
    def scrollbar_rect(self):
        return pygame.Rect(self.rect.right + 4, self.rect.y, 4, self.rect.height)

    def click_scrollbar(self, position):
        if self.max_offset and self.scrollbar_rect.collidepoint(position):
            fraction = (position[1] - self.rect.y) / max(1, self.rect.height - 1)
            self.offset = round(fraction * self.max_offset)
            return True
        return False

    def draw(self, surface):
        old_clip = surface.get_clip()
        surface.set_clip(self.rect.clip(old_clip))
        try:
            visible = self.images[self.offset:self.offset + self.visible_rows]
            for row, image in enumerate(visible):
                surface.blit(image, (self.rect.x, self.rect.y + row * self.line_height))
        finally:
            surface.set_clip(old_clip)
        if self.max_offset:
            track = self.scrollbar_rect
            pygame.draw.rect(surface, (227, 190, 137), track)
            thumb_height = max(8, round(track.height * self.visible_rows / len(self.lines)))
            top = round((track.height - thumb_height) * self.offset / self.max_offset)
            pygame.draw.rect(surface, INK, (track.x, track.y + top, track.width, thumb_height))


class UI:
    def __init__(self, assets):
        self.assets = assets
        self.small = assets.font(12)
        self.caption = self.small
        self.prompt = assets.font(8)
        self.micro = assets.font(6)
        self.bait = self.micro
        self.body = assets.font(16)
        self.heading = assets.font(24)
        self.title = assets.font(24)
        from fih.ui.status_icons import StatusIcons
        self.status_icons = StatusIcons(assets)
        self.shade = pygame.Surface((480, 270), pygame.SRCALPHA)
        self.shade.fill((37, 39, 42, 112))
        self.favorite_marks = {}
        self.favorite_button_marks = {}
        points = ((3,0),(4,2),(6,2),(5,4),(6,6),(3,5),(0,6),(1,4),(0,2),(2,2))
        for active in (False, True):
            mark = pygame.Surface((7,7), pygame.SRCALPHA)
            pygame.draw.polygon(mark, (239,185,78) if active else CREAM, points)
            pygame.draw.polygon(mark, INK, points, 1)
            self.favorite_marks[active] = mark
            self.favorite_button_marks[active] = pygame.transform.scale(mark,(14,14))

    def label(self, surface, label, pos, font=None, center=False, width=None, color=INK):
        return text(surface, label, pos, font or self.body, color, center, width)

    def outlined_label(self, surface, label, pos, font=None, center=False, color=CREAM, width=None):
        """Crisp lettering over scenery, with no panel or filled background."""
        font = font or self.small
        for dx, dy in ((-1, -1), (0, -1), (1, -1), (-1, 0), (1, 0), (-1, 1), (0, 1), (1, 1)):
            self.label(surface, label, (pos[0] + dx, pos[1] + dy), font, center=center, color=(26, 21, 18), width=width)
        return self.label(surface, label, pos, font, center=center, color=color, width=width).inflate(2, 2)

    def world_text(self, surface, message, anchor, bounds, width=220):
        """Wrap above an actor and keep all outlined glyphs inside the world."""
        bounds = pygame.Rect(bounds)
        font = self.prompt
        lines = wrap_lines(message, font, min(width, bounds.width - 2))
        step = font.get_height() + 2
        block = pygame.Rect(0, 0, max(font.size(line)[0] for line in lines) + 2,
                            len(lines) * step)
        block.midbottom = (round(anchor[0]), round(anchor[1]))
        block.clamp_ip(bounds)
        for index, line in enumerate(lines):
            self.outlined_label(surface, line,
                                (block.centerx, block.top + 1 + index * step + font.get_height() // 2),
                                font=font, center=True)
        return block

    def paragraph(self, surface, label, rect, font=None, color=INK):
        """Word-wrap and clip as a final guard; split long single tokens too."""
        font = font or self.body
        rect = pygame.Rect(rect)
        lines = wrap_lines(label, font, rect.width)
        old_clip = surface.get_clip()
        surface.set_clip(rect.clip(old_clip))
        try:
            for row, line in enumerate(lines):
                y = rect.y + row * (font.get_linesize() + 2)
                if y + font.get_height() > rect.bottom:
                    break
                self.label(surface, line, (rect.x, y), font=font, color=color)
        finally:
            surface.set_clip(old_clip)
        return len(lines) * (font.get_linesize() + 2)


@dataclass
class MenuItem:
    label: str
    action: object
    enabled: bool = True


class Menu:
    """Keyboard and mouse navigation, skipping disabled items on keyboard input."""
    def __init__(self, app, items, x, y, width=180, row_height=27, gap=7):
        self.app = app
        self.items = items
        self.rects = [pygame.Rect(x, y + n * (row_height + gap), width, row_height)
                      for n in range(len(items))]
        self.selected = next((n for n, item in enumerate(items) if item.enabled), 0)

    def move(self, delta):
        for _ in self.items:
            self.selected = move_selection(self.selected, delta, len(self.items))
            if self.items[self.selected].enabled:
                self.app.audio.play_sfx("select")
                break

    def activate(self):
        item = self.items[self.selected]
        self.app.audio.play_sfx("confirm" if item.enabled else "locked")
        if item.enabled:
            item.action()

    def handle_event(self, event):
        if event.type == pygame.KEYDOWN:
            if event.key in (pygame.K_UP, pygame.K_w):
                self.move(-1)
            elif event.key in (pygame.K_DOWN, pygame.K_s):
                self.move(1)
            elif event.key in (pygame.K_RETURN, pygame.K_KP_ENTER):
                self.activate()
        elif event.type in (pygame.MOUSEMOTION, pygame.MOUSEBUTTONDOWN):
            pos = self.app.logical_mouse(event.pos)
            if pos is None:
                return
            for index, rect in enumerate(self.rects):
                if rect.collidepoint(pos):
                    self.selected = index
                    if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                        self.activate()
                    break

    def draw(self, surface):
        for index, item in enumerate(self.items):
            button(surface, self.rects[index], item.label, selected=index == self.selected,
                   disabled=not item.enabled, font=self.app.ui.body)
