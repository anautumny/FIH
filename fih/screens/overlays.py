"""Pause, information and confirmation screens isolate input from the world."""
import pygame

from fih.core.state import State
from fih.ui.widgets import Menu, MenuItem, ScrollText, button, panel


class MessageState(State):
    transparent = True

    def __init__(self, app, title, message):
        super().__init__(app)
        self.title, self.message = title, message
        self.content = ScrollText(message, (64, 76, 352, 100), app.ui.body)
        self.menu = Menu(app, [MenuItem("Back / Esc", app.states.pop)], 170, 198, 140, 26)

    def handle_event(self, event):
        if event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
            self.app.states.pop()
        elif event.type == pygame.MOUSEWHEEL:
            self.content.scroll(-event.y * 3)
        elif event.type == pygame.KEYDOWN and event.key in (pygame.K_UP, pygame.K_DOWN, pygame.K_PAGEUP, pygame.K_PAGEDOWN, pygame.K_HOME, pygame.K_END) and self.content.max_offset:
            rows = {pygame.K_UP: -1, pygame.K_DOWN: 1, pygame.K_PAGEUP: -self.content.visible_rows,
                    pygame.K_PAGEDOWN: self.content.visible_rows, pygame.K_HOME: -self.content.max_offset,
                    pygame.K_END: self.content.max_offset}
            self.content.scroll(rows[event.key])
        else:
            self.menu.handle_event(event)

    def draw(self, surface):
        ui = self.app.ui
        surface.blit(ui.shade, (0, 0))
        panel(surface, (42, 32, 396, 206))
        ui.label(surface, self.title, (240, 52), ui.heading, center=True, width=364)
        self.content.draw(surface)
        if self.content.max_offset:
            ui.label(surface, "Scroll: wheel or Up/Down", (64, self.content.rect.bottom + 4), ui.small)
        self.menu.draw(surface)

class SaveErrorState(MessageState):
    """One recoverable save-error overlay, even after repeated close attempts."""
    def __init__(self, app):
        super().__init__(app, "Could not save",
            "Progress could not be written. Check that the save folder is writable, then try again.")


class RegionUnlockedState(MessageState):
    """The unlock is already saved; travel now or keep fishing on this shore."""
    def __init__(self, app, completed_region, next_region):
        self.completed_region, self.next_region = completed_region, next_region
        current = app.data.levels[completed_region]['name']
        destination = app.data.levels[next_region]['name']
        trophy = app.data.fish[app.data.levels[completed_region]['boss_id']]['name']
        super().__init__(app, 'Congratulations!',
                         f'{current} index complete!\n{trophy} trophy collected!\nNew island unlocked: {destination}\n'
                         'Your trophy and rewards are saved.\nProceed now, or visit later with M.')
        self.menu = Menu(app, [MenuItem('Proceed', self.proceed),
                               MenuItem('Stay here', app.states.pop)], 78, 198, 152, 26)
        self.menu.rects[1].topleft = (250, 198)
        self.menu.selected = 1

    def proceed(self):
        try:
            self.app.travel(self.next_region)
        except ValueError as exc:
            message = f'The island stays unlocked.\n{exc}\nChoose Stay here to keep fishing.'
            self.content = ScrollText(message, (64, 76, 352, 100), self.app.ui.body)

    def handle_event(self, event):
        if event.type == pygame.KEYDOWN and event.key in (pygame.K_LEFT, pygame.K_RIGHT):
            self.menu.move(-1 if event.key == pygame.K_LEFT else 1)
        else:
            super().handle_event(event)


class ConfirmState(MessageState):
    def __init__(self, app, title, message, confirm):
        super().__init__(app, title, message)
        self.content = ScrollText(message, (64, 76, 352, 68), app.ui.body)
        self.menu = Menu(app, [MenuItem("Keep adventure", app.states.pop),
                              MenuItem("Start new adventure", confirm)],
                         144, 164, 192, 23, 7)


class PauseState(State):
    transparent = True

    def enter(self):
        self.can_travel = len(self.app.states.stack) > 1 and hasattr(self.app.states.stack[-2], 'using_rod')
        self.menu = Menu(self.app, [
            MenuItem("Resume", self.app.states.pop),
            MenuItem("Controls", self.controls),
            MenuItem("Save & Main Menu", self.to_menu),
            MenuItem("Save & Quit", self.app.request_quit),
            MenuItem("Sound", self.sound),
            MenuItem("Display", self.display),
            MenuItem("Settings", self.settings),
            MenuItem('Islands', self.islands, self.can_travel),
        ], 151, 67, 178, 18, 3)

    def islands(self):
        from fih.screens.sea_chart import SeaChartState
        self.app.states.push(SeaChartState(self.app, on_select=self.select_island))

    def select_island(self, region):
        if region == self.app.progress.current_region:
            self.app.states.pop()
            self.app.states.pop()
        else:
            self.app.travel(region)

    def sound(self):
        self.app.states.push(SoundState(self.app))

    def display(self):
        self.app.states.push(DisplayState(self.app))

    def settings(self):
        from fih.screens.settings import SettingsState
        self.app.states.push(SettingsState(self.app))

    def controls(self):
        self.app.states.push(ControlsState(self.app))

    def to_menu(self):
        from fih.screens.main_menu import MainMenuState
        if self.app.save_progress():
            self.app.states.reset(MainMenuState(self.app))

    def handle_event(self, event):
        if event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
            self.app.states.pop()
        else:
            self.menu.handle_event(event)

    def draw(self, surface):
        surface.blit(self.app.ui.shade, (0, 0))
        panel(surface, (124, 28, 232, 226))
        self.app.ui.label(surface, "Paused", (240, 50), self.app.ui.heading, center=True)
        self.menu.draw(surface)
        hint = 'Esc: resume' if self.can_travel else 'Return to shore to travel.'
        self.app.ui.label(surface, hint, (240, 239), self.app.ui.small, center=True)


class ControlsState(MessageState):
    def __init__(self, app):
        super().__init__(app, "Controls", "")
        self.menu = Menu(app, [MenuItem("Back", app.states.pop)], 174, 224, 132, 22)
        self.page = 0
        self.prev_rect = pygame.Rect(62, 224, 92, 22)
        self.next_rect = pygame.Rect(326, 224, 92, 22)

    def handle_event(self, event):
        if event.type == pygame.KEYDOWN and event.key in (pygame.K_TAB, pygame.K_LEFT, pygame.K_RIGHT):
            self.page = (self.page + (-1 if event.key == pygame.K_LEFT else 1)) % 3
        elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            pos = self.app.logical_mouse(event.pos)
            if pos and self.prev_rect.collidepoint(pos): self.page = (self.page - 1) % 3
            elif pos and self.next_rect.collidepoint(pos): self.page = (self.page + 1) % 3
            else: super().handle_event(event)
        else:
            super().handle_event(event)

    def draw(self, surface):
        ui = self.app.ui
        surface.blit(ui.shade, (0, 0))
        panel(surface, (43, 15, 394, 242))
        ui.label(surface, f"Controls {self.page + 1}/3", (240, 36), ui.heading, center=True)
        pages = [
            [("A / D, Left / Right", "Walk"), ("E", "Talk / open merchant choices"),
             ("1 / F", "Hold/stow rod / cast/pull"), ("2 / I", "Equipment Bag: rods / bait"),
             ("3 / B", "Fish index and hints"), ("` (backtick)", "Inventory: F star, Enter hold"),
             ("M / T", "Sea Chart / skip day-night"),
             ("N / H", "Next phase / status details"),
             ("F11 / Alt+Enter", "Toggle fullscreen"),
             ("Esc / F1", "Pause / quick help")],
            [("F", "Cast / pull before a bite"), ("Q / W / E / R", "Time tap as shake rings meet"),
             ("Space on bite", "Hook the fish"),
             ("Hold Space", "Raise the green control bar"), ("Release Space", "Let the control bar fall"),
             ("WASD / arrows", "Move hook during boss attacks"),
             ("Boss line breaks", "Cast and hook the fish again"), ("Q", "Leave a boss encounter"),
             ("Escape", "Pause without losing the line")],
            [("Arrows / Enter", "Select / buy / equip / sell"), ("Left / Right", "NPC choices / scroll details"),
             ("Space in bait shop", "Equip selected bait"), ("X in bait shop", "Buy five bait"),
             ("U in bait shop", "Fish without bait"), ("S at fish merchant", "Review Sell All; keep stars"),
             ("Tab in fish index", "Current / all islands"),
             ("Tab in Bag", "Switch rods / bait"),
             ("Wheel / Page Up/Down", "Scroll lists or dialogue")],
        ]
        rows = pages[self.page]
        for index, (keys, action) in enumerate(rows):
            ui.label(surface, keys, (61, 58 + index * 15), ui.small, width=136)
            ui.label(surface, action, (204, 58 + index * 15), ui.small, width=213)
        ui.label(surface, "Tab or Left/Right: change page", (240, 211),
                 ui.small, center=True, width=356)
        button(surface, self.prev_rect, "< Prev", font=ui.body)
        button(surface, self.next_rect, "Next >", font=ui.body)
        self.menu.draw(surface)


class DisplayState(MessageState):
    def __init__(self, app):
        super().__init__(app, 'Display', '')
        self.content = ScrollText('F11 or Alt+Enter switches modes.\nYour choice is saved automatically.\n'
                                  'Windowed mode fits your screen.', (64, 76, 352, 44), app.ui.small)
        self.menu = Menu(app, [MenuItem('', app.toggle_fullscreen),
                               MenuItem('Back', app.states.pop)], 132, 126, 216, 26, 12)

    def draw(self, surface):
        self.menu.items[0].label = 'Fullscreen: ' + ('On' if self.app.fullscreen else 'Off')
        super().draw(surface)
        self.app.ui.label(surface, self.app.display_settings.error, (240, 207),
                          self.app.ui.small, center=True, width=352)


class SoundState(MessageState):
    def __init__(self, app):
        super().__init__(app, "Sound", "")
        self.previous_volume = app.audio.master_volume or 1.0
        self.preview_rarity = 0
        self.last_preview = None
        self.rarities = tuple(app.audio.CATCH_SOUNDS)
        self.channels = ('master', 'music', 'ambience', 'sfx')
        self.selected_channel = 0
        self.minus_rects = [pygame.Rect(100, 46 + index * 28, 34, 22) for index in range(4)]
        self.plus_rects = [pygame.Rect(346, 46 + index * 28, 34, 22) for index in range(4)]
        self.minus_rect, self.plus_rect = self.minus_rects[0], self.plus_rects[0]
        self.preview_rect = pygame.Rect(76, 195, 154, 24)
        self.mute_rect = pygame.Rect(250, 195, 154, 24)
        self.menu.rects[0] = pygame.Rect(170, 229, 140, 24)

    def level(self, channel):
        return self.app.audio.master_volume if channel == 'master' else self.app.audio.levels[channel]

    def set_level(self, channel, value):
        if channel == 'master': self.app.audio.set_volume(value)
        else: self.app.audio.set_category(channel, value)
        self.app.sound_settings.save(self.app.audio)

    def adjust(self, amount):
        channel = self.channels[self.selected_channel]
        self.set_level(channel, round(self.level(channel) + amount, 2))

    def preview(self):
        self.last_preview = self.rarities[self.preview_rarity]
        self.app.audio.catch(self.last_preview)
        self.preview_rarity = (self.preview_rarity + 1) % len(self.rarities)

    def toggle_mute(self):
        if self.app.audio.master_volume:
            self.previous_volume = self.app.audio.master_volume
            self.set_level('master', 0)
        else:
            self.set_level('master', self.previous_volume)

    def handle_event(self, event):
        if event.type == pygame.KEYDOWN and event.key == pygame.K_t:
            self.preview()
        elif event.type == pygame.KEYDOWN and event.key in (pygame.K_UP, pygame.K_DOWN):
            self.selected_channel = (self.selected_channel + (-1 if event.key == pygame.K_UP else 1)) % 4
        elif event.type == pygame.KEYDOWN and event.key in (pygame.K_LEFT, pygame.K_RIGHT, pygame.K_MINUS, pygame.K_EQUALS):
            amount = -.1 if event.key in (pygame.K_LEFT, pygame.K_MINUS) else .1
            self.adjust(amount)
        elif event.type == pygame.KEYDOWN and event.key == pygame.K_SPACE:
            self.toggle_mute()
        elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            pos = self.app.logical_mouse(event.pos)
            if pos:
                for index, (minus, plus) in enumerate(zip(self.minus_rects, self.plus_rects)):
                    if minus.collidepoint(pos) or plus.collidepoint(pos):
                        self.selected_channel = index
                        self.adjust(-.1 if minus.collidepoint(pos) else .1)
                        return
                if self.preview_rect.collidepoint(pos): self.preview()
                elif self.mute_rect.collidepoint(pos): self.toggle_mute()
                else: super().handle_event(event)
        else:
            super().handle_event(event)

    def draw(self, surface):
        ui = self.app.ui
        surface.blit(ui.shade, (0, 0))
        panel(surface, (42, 10, 396, 250))
        ui.label(surface, 'Sound' if self.app.audio.enabled else 'Sound (unavailable)', (240, 29), ui.heading, center=True)
        for index, channel in enumerate(self.channels):
            y = 46 + index * 28
            name = {'sfx': 'Effects', 'ambience': 'Ambience / waves'}.get(channel, channel.title())
            ui.label(surface, f'{name}: {self.level(channel):.0%}', (240, y + 11), center=True)
            if self.selected_channel == index: ui.label(surface, '>', (151, y + 4))
            button(surface, self.minus_rects[index], '-', font=ui.body)
            button(surface, self.plus_rects[index], '+', font=ui.body)
        ui.label(surface, 'Up/Down: choose. Left/Right: adjust. Space: mute.', (240, 164), ui.small, center=True, width=364)
        preview = "Next preview: " + self.rarities[self.preview_rarity].title()
        if self.last_preview: preview = f"Preview: {self.last_preview.title()}  |  Next: {self.rarities[self.preview_rarity].title()}"
        ui.label(surface, self.app.sound_settings.error or preview, (240, 181), ui.small, center=True, width=364)
        button(surface, self.preview_rect, "Test catch / T", font=ui.body)
        button(surface, self.mute_rect, "Mute" if self.app.audio.master_volume else "Unmute", font=ui.body)
        self.menu.draw(surface)


class CreditsState(MessageState):
    def __init__(self, app):
        super().__init__(app, "Credits", "")
        self.menu = Menu(app, [MenuItem("Back", app.states.pop)], 174, 220, 132, 23)
        self.content = ScrollText(
            "RAFFISHING\n"
            "Matt Daniel Delotavo\nGerald Orillo\nRaffy Ramos\nKarl John Troy Cuello\n\n"
            "A college fishing adventure project.\n\n"
            "Original pixel art, synthesized music and reference code were created with ChatGPT assistance. "
            "The existing FIH asset library and credits are preserved.\n\n"
            "Pixel font: Spleen by Frederic Cambus, BSD 2-Clause.\n\n"
            "Small HUD font: X.Org Misc Fixed 4x6, public domain.\n\n"
            "Built with Python and Pygame. Full credits: README.md. "
            "Font license: assets/fonts/spleen/LICENSE.",
            (72, 68, 336, 131), app.ui.small)

    def draw(self, surface):
        ui = self.app.ui
        surface.blit(ui.shade, (0, 0))
        panel(surface, (53, 22, 374, 230))
        ui.label(surface, "Fish, Index, Hunt", (240, 44), ui.heading, center=True)
        self.content.draw(surface)
        if self.content.max_offset:
            ui.label(surface, "Scroll for full credits", (240, 207), ui.small, center=True)
        self.menu.draw(surface)
