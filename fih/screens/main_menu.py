"""Clean title and text-only actions, with Continue only for a valid save."""
from fih.core.state import State
from fih.ui.widgets import Menu, MenuItem, CREAM


class TitleMenu(Menu):
    def draw(self, surface):
        ui = self.app.ui
        for index, (rect, item) in enumerate(zip(self.rects, self.items)):
            selected = index == self.selected
            color = (239, 185, 78) if selected else CREAM
            label = ui.label(surface, item.label, rect.center, ui.body, center=True, color=color)
            if selected:
                ui.label(surface, '>', (label.left - 16, rect.centery), ui.small, center=True, color=color)


class MainMenuState(State):
    def __init__(self, app):
        super().__init__(app)
        self.elapsed = 0.0

    def enter(self):
        self.app.progress = None
        self.app.world = self.app.get_world("level_01")
        self.saved = self.app.saves.load()
        self.save_notice = 'Save could not load. Original kept.' if self.saved is None and self.app.saves.error else ''
        self.app.audio.play_music("main_menu")
        self.app.audio.play_ambience("ocean_waves")
        items = [MenuItem('Continue', self.continue_game)] if self.saved is not None else []
        items.extend([
            MenuItem("New Adventure", self.new_game),
            MenuItem('Islands', self.islands),
            MenuItem("Controls", self.controls),
            MenuItem("Sound", self.sound),
            MenuItem("Display", self.display),
            MenuItem("Settings", self.settings),
            MenuItem("Credits", self.credits),
            MenuItem("Quit", self.app.request_quit),
        ])
        self.menu = TitleMenu(self.app, items, 142, 94 if self.saved is not None else 106,
                              width=196, row_height=16, gap=2)

    def islands(self):
        from fih.screens.sea_chart import SeaChartState
        from fih.core.save import Progress
        notice = ('Choose Balaring Harbor to select your angler.' if self.saved is None else
                  'Choose an unlocked island to continue your adventure.')
        self.app.states.push(SeaChartState(self.app, progress=self.saved or Progress(),
                                          on_select=self.select_island, notice=notice))

    def select_island(self, region):
        if self.saved is None:
            from fih.screens.character import CharacterSelectState
            self.app.states.reset(CharacterSelectState(self.app))
        elif region == self.saved.current_region and not (region=='final_boss' and 'abyssal_serpent' in self.saved.captured_bosses):
            self.continue_game()
        else:
            previous = self.app.progress
            self.app.progress = self.saved
            try:
                self.app.travel(region)
            except ValueError:
                self.app.progress = previous
                raise

    def sound(self):
        from fih.screens.overlays import SoundState
        self.app.states.push(SoundState(self.app))

    def display(self):
        from fih.screens.overlays import DisplayState
        self.app.states.push(DisplayState(self.app))

    def settings(self):
        from fih.screens.settings import SettingsState
        self.app.states.push(SettingsState(self.app))

    def new_game(self):
        from fih.screens.character import CharacterSelectState
        from fih.screens.overlays import ConfirmState
        if self.saved is not None:
            self.app.states.push(ConfirmState(self.app, "Start a new adventure?",
                "Your current saved adventure will be replaced when you enter the harbor.",
                lambda: self.app.states.reset(CharacterSelectState(self.app))))
        else:
            self.app.states.replace(CharacterSelectState(self.app))

    def continue_game(self):
        from fih.screens.harbor import HarborState
        self.app.progress = self.saved
        self.app.world = self.app.get_world(self.saved.current_region)
        from fih.screens.abyss import AbyssState
        state = AbyssState(self.app) if self.saved.current_region == 'final_boss' else HarborState(self.app)
        self.app.states.reset(state)

    def controls(self):
        from fih.screens.overlays import ControlsState
        self.app.states.push(ControlsState(self.app))

    def credits(self):
        from fih.screens.overlays import CreditsState
        self.app.states.push(CreditsState(self.app))

    def handle_event(self, event):
        self.menu.handle_event(event)

    def update(self, dt):
        self.elapsed += dt

    def draw(self, surface):
        self.app.menu_background.draw(surface, self.elapsed)
        ui = self.app.ui
        ui.label(surface, "F I H", (240, 41), ui.title, center=True, color=CREAM)
        ui.label(surface, "FISH / INDEX / HUNT", (240, 69), ui.small, center=True, color=CREAM)
        if self.save_notice:
            ui.label(surface, self.save_notice, (240, 88), ui.prompt, center=True, color=CREAM)
        self.menu.draw(surface)
