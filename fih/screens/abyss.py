"""Cast from the fixed final shore to hook the Serpent; permanent Victory."""
import pygame

from fih.core.state import State
from fih.ui.widgets import Menu, MenuItem, panel
from fih.screens.harbor import HarborState


class AbyssState(HarborState):
    @property
    def scene_phase(self):
        return 'night'

    def update_music(self):
        if self.music_period != 'abyss':
            self.app.audio.play_music('final_boss')
            self.app.audio.play_ambience('ocean_waves')
            self.music_period = 'abyss'

    def enter(self):
        super().enter()
        self.notice = "F: Cast into the deep\nAn ancient presence waits below\nM: Sea Chart   B: Fish clues"


class VictoryState(State):
    def enter(self):
        self.elapsed = 0
        self.rod = self.app.assets.image(self.app.data.rods["leviathan_rod"]["sprite"], (48, 48))
        self.menu = Menu(self.app, [MenuItem("Sea Chart", self.chart), MenuItem("Main Menu", self.main_menu)],
                         100, 199, 128, 24, 8)
        self.menu.rects[1].topleft = (252, 199)
        self.app.audio.stop_ambience()
        self.app.audio.play_music("victory")

    def chart(self):
        from fih.screens.sea_chart import SeaChartState
        self.app.states.push(SeaChartState(self.app))

    def main_menu(self):
        from fih.screens.main_menu import MainMenuState
        self.app.states.reset(MainMenuState(self.app))

    def handle_event(self, event):
        if event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
            self.main_menu()
        elif event.type == pygame.KEYDOWN and event.key == pygame.K_m:
            self.chart()
        elif event.type == pygame.KEYDOWN and event.key in (pygame.K_LEFT, pygame.K_RIGHT):
            self.menu.move(-1 if event.key == pygame.K_LEFT else 1)
        else:
            self.menu.handle_event(event)

    def update(self, dt): self.elapsed += dt

    def draw(self, surface):
        self.app.world.draw(surface, self.elapsed, phase="night")
        surface.blit(self.app.ui.shade, (0, 0))
        panel(surface, (66, 30, 348, 210))
        ui = self.app.ui
        ui.label(surface, "VICTORY", (240, 55), ui.title, center=True)
        surface.blit(self.rod, self.rod.get_rect(center=(240, 108)))
        ui.label(surface, "Abyssal Serpent captured!", (240, 149), ui.heading, center=True, width=320)
        indexed=self.app.data.indexed_fish
        count=sum(f['id'] in self.app.progress.discoveries for f in indexed)
        ui.label(surface, f"Leviathan Rod awarded. Index {count}/{len(indexed)} complete.", (240, 174), ui.small, center=True, width=318)
        self.menu.draw(surface)
