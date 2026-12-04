"""One-time, original sea-themed reflection and scrolling project credits."""
import pygame

from fih.core.state import State
from fih.ui.widgets import wrap_lines


class EndingState(State):
    pausable = True
    SCROLL_SPEED = 8

    def __init__(self, app):
        super().__init__(app)
        story = app.assets.json('data/story/ending.json')
        self.scroll = 0.0
        self.elapsed = 0.0
        self.finished = False
        self.fast_forward_ready = False
        self.lines = []
        y = 0
        def add(text, font, color=(245,230,204), gap=14):
            nonlocal y
            for line in wrap_lines(text, font, 340):
                self.lines.append((font.render(line, False, color), y))
                y += font.get_linesize()+4
            y += gap
        add(story['title'], app.ui.heading, (239,185,78), 28)
        for verse in story['verses']:
            add(verse, app.ui.small)
        add(story['credits_title'], app.ui.body, (239,185,78), 14)
        for name in story['names']:
            add(name, app.ui.small, gap=4)
        y += 20
        for text in story['acknowledgements']:
            add(text, app.ui.small)
        self.total_height = y

    def enter(self):
        self.app.audio.stop_ambience()
        self.app.audio.play_music('victory')

    def finish(self):
        if self.finished:
            return
        self.finished = True
        from fih.screens.abyss import VictoryState
        self.app.states.replace(VictoryState(self.app))

    def handle_event(self, event):
        if event.type == pygame.KEYDOWN and event.key in (pygame.K_ESCAPE, pygame.K_RETURN):
            self.finish()

    def update(self, dt):
        self.elapsed += dt
        held = pygame.key.get_pressed()[pygame.K_SPACE]
        if not held:
            self.fast_forward_ready = True
        speed = self.SCROLL_SPEED * (4 if held and self.fast_forward_ready else 1)
        self.scroll += dt*speed
        if self.scroll > self.total_height+280:
            self.finish()

    def draw(self, surface):
        surface.fill((23,33,43))
        for index in range(36):
            x, y = (index*137+17)%480, (index*61+9)%240
            pygame.draw.rect(surface, (76,91,103), (x,y,1,1))
        old_clip = surface.get_clip()
        surface.set_clip(pygame.Rect(36, 20, 408, 220).clip(old_clip))
        for image, offset in self.lines:
            y = round(250+offset-self.scroll)
            if -image.get_height() < y < 240:
                surface.blit(image, image.get_rect(midtop=(240,y)))
        surface.set_clip(old_clip)
        self.app.ui.label(surface, 'Hold Space: faster | Enter / Esc: skip', (240,254),
                          self.app.ui.small, center=True, color=(205,197,181), width=440)
