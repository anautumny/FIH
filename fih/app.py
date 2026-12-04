"""Application ownership: display, clock, shared services and active states."""
from __future__ import annotations

import logging
from pathlib import Path

import pygame

from fih.audio.manager import AudioManager
from fih.ui.components import set_image_loader
from fih.core.assets import AssetManager
from fih.core.config import Config, FPS, INTERNAL_SIZE, MAX_FRAME_SECONDS, TITLE, viewport, fit_window_size
from fih.core.data import GameData
from fih.core.save import SaveManager
from fih.core.state import StateManager
from fih.ui.widgets import UI
from fih.core.settings import SoundSettings, DisplaySettings
from fih.world.harbor import HarborWorld

REPEAT_NAVIGATION_KEYS = frozenset((pygame.K_UP, pygame.K_DOWN, pygame.K_LEFT, pygame.K_RIGHT,
    pygame.K_PAGEUP, pygame.K_PAGEDOWN, pygame.K_HOME, pygame.K_END,
    pygame.K_w, pygame.K_a, pygame.K_s, pygame.K_d))


class GameApp:
    def __init__(self, config=None):
        self.config = config or Config()
        pygame.display.init()
        pygame.font.init()
        self._present_target = self._present_window = None
        self._present_window_size = None
        self.display_settings = DisplaySettings(Path(self.config.save_path).parent / 'display-settings.json')
        self.fullscreen = False
        self.windowed_size = fit_window_size(self.config.window_size, pygame.display.get_desktop_sizes()[0])
        self.window = pygame.display.set_mode(self.windowed_size, pygame.RESIZABLE)
        if self.display_settings.fullscreen:
            self.set_fullscreen(True, save=False)
        pygame.display.set_caption(TITLE)
        self.canvas = pygame.Surface(INTERNAL_SIZE).convert()
        self.clock = pygame.time.Clock()
        self.assets = AssetManager(self.config.root)
        pygame.display.set_icon(self.assets.image('assets/app/fih-icon.png'))
        self.data = GameData(self.assets)
        set_image_loader(self.assets.image)
        self.ui = UI(self.assets)
        from fih.ui.menu_background import MenuBackground
        self.menu_background = MenuBackground(self.assets)
        from fih.ui.reeling import VerticalPanel
        self.reeling_panel = VerticalPanel(self.assets)
        self.sound_settings = SoundSettings(Path(self.config.save_path).parent / 'sound-settings.json')
        self.audio = AudioManager(self.config.root, enabled=self.config.audio_enabled,
                                  levels=self.sound_settings.values)
        self.audio.set_volume(self.sound_settings.values['master'])
        self.world = HarborWorld(self.assets)
        self.worlds = {"level_01": self.world}
        self.saves = SaveManager(self.config.save_path, self.data)
        self.progress = None
        self.states = StateManager()
        self.running = True
        from fih.screens.main_menu import MainMenuState
        self.states.push(MainMenuState(self))

    def set_fullscreen(self, fullscreen, save=True):
        if fullscreen == self.fullscreen:
            return
        if not self.fullscreen:
            self.windowed_size = self.window.get_size()
        # SDL replaces the display storage; release any subsurface first.
        self._present_target = self._present_window = None
        size = ((0, 0) if fullscreen else
                fit_window_size(self.windowed_size, pygame.display.get_desktop_sizes()[0]))
        try:
            self.window = pygame.display.set_mode(size, pygame.FULLSCREEN if fullscreen else pygame.RESIZABLE)
            if not fullscreen and self.window.get_size() != size:
                # Some SDL backends keep the fullscreen dimensions on exit.
                from pygame._sdl2.video import Window
                Window.from_display_module().size = size
                self.window = pygame.display.get_surface()
        except pygame.error:
            self.window = pygame.display.set_mode((0, 0) if self.fullscreen else self.windowed_size,
                                                 pygame.FULLSCREEN if self.fullscreen else pygame.RESIZABLE)
            self.display_settings.error = 'Display mode unavailable. Try again.'
            return
        self.fullscreen = fullscreen
        if save:
            self.display_settings.save(fullscreen)

    def toggle_fullscreen(self):
        self.set_fullscreen(not self.fullscreen)

    def apply_cheat(self, code):
        from fih.gameplay.cheats import code_region, prepare_code
        from fih.screens.harbor import HarborState
        from fih.screens.abyss import AbyssState
        if self.progress is None:
            raise ValueError('Start an adventure first.')
        region = code_region(code, self.progress.current_region)
        world = self.get_world(region)
        # Commit any earned catch before replacing the active screen.
        if not self.save_progress():
            raise ValueError('Could not save. Code was not applied.')
        progress = prepare_code(self.data, self.progress, code, world.map['spawn'][0])
        source_shore = next((state for state in self.states.stack if isinstance(state, HarborState)), None)
        full_unlock = code.strip().upper() == 'BALIKPASSION'
        held_index = None
        if full_unlock and source_shore is not None:
            progress.player_x = float(source_shore.player.x)
            held_index = next((i for i, catch in enumerate(self.progress.inventory_fish)
                               if catch is source_shore.held_catch), None)
        if not self.saves.save(progress):
            raise ValueError('Could not save. Code was not applied.')
        self.progress, self.world = progress, world
        if full_unlock:
            from fih.screens.overlays import MessageState
            shore = AbyssState(self) if region == 'final_boss' else HarborState(self)
            self.states.reset(shore)
            if source_shore is not None:
                shore.player.facing = source_shore.player.facing
                shore.camera = source_shore.camera
                shore.selected_slot = source_shore.selected_slot
                if held_index is not None:
                    shore.held_catch = progress.inventory_fish[held_index]
                shore.sync_held_rod()
            self.states.push(MessageState(self, 'Everything unlocked',
                'All islands and equipment unlocked.\nFish index revealed.\n'
                'At least 100 of every bait.\n+1,000,000 gold.'))
        else:
            from fih.screens.boss import BossState
            shore = AbyssState(self) if region == 'final_boss' else HarborState(self)
            self.states.reset(shore)
            self.states.push(BossState(self, shore, self.data.levels[region]['boss_id']))

    def get_world(self, region):
        if region not in self.worlds:
            self.worlds[region] = HarborWorld(self.assets, region)
        return self.worlds[region]

    def travel(self, region):
        if region not in self.progress.unlocked_regions:
            raise ValueError("This region is still locked.")
        if region == "final_boss" and "abyssal_serpent" not in self.progress.captured_bosses:
            from fih.fishing.rules import boss_rod_ready
            boss = self.data.fish['abyssal_serpent']
            if not boss_rod_ready(boss, self.data.rods.get(self.progress.equipped_rod)):
                raise ValueError('Equip the Abyssal Rod or a stronger rod (2,500 kg+) before entering the final encounter.')
        world = self.get_world(region)
        old = (self.progress.current_region, self.progress.player_x)
        self.progress.current_region, self.progress.player_x = region, float(world.map["spawn"][0])
        if not self.saves.save(self.progress):
            self.progress.current_region, self.progress.player_x = old
            raise ValueError("Travel could not be saved. Please try again.")
        self.world = world
        from fih.screens.harbor import HarborState
        from fih.screens.abyss import AbyssState
        self.states.reset(AbyssState(self) if region == "final_boss" else HarborState(self))

    def logical_mouse(self, position):
        x, y, width, height = viewport(self.window.get_size())
        if not pygame.Rect(x, y, width, height).collidepoint(position):
            return None
        return ((position[0] - x) * INTERNAL_SIZE[0] // width,
                (position[1] - y) * INTERNAL_SIZE[1] // height)

    def save_progress(self):
        if self.progress is None:
            return True
        ready = all(state.prepare_save() for state in tuple(self.states.stack))
        if ready and self.saves.save(self.progress):
            return True
        from fih.screens.overlays import SaveErrorState
        logging.getLogger(__name__).error(self.saves.error)
        if not any(isinstance(state, SaveErrorState) for state in self.states.stack):
            self.states.push(SaveErrorState(self))
        return False

    def request_quit(self):
        if self.save_progress():
            self.running = False

    def handle_events(self, events):
        transitioned = False
        for event in events:
            # Held navigation remains responsive. Confirmations, casts, menus
            # and toggles require a fresh press, including after a state change.
            # Continuous movement/reeling still reads get_pressed in update.
            if (event.type == pygame.KEYDOWN and getattr(event, 'repeat', False)
                    and event.key not in REPEAT_NAVIGATION_KEYS):
                continue
            previous = self.states.current
            if event.type == pygame.QUIT:
                self.request_quit()
            elif event.type == pygame.VIDEORESIZE:
                if not self.fullscreen:
                    self.windowed_size = (max(1, event.w), max(1, event.h))
                    self._present_target = self._present_window = None
                    self.window = pygame.display.set_mode(self.windowed_size, pygame.RESIZABLE)
            elif event.type == pygame.WINDOWFOCUSLOST:
                from fih.screens.overlays import PauseState
                if getattr(self.states.current, "pausable", False):
                    self.states.push(PauseState(self))
            elif not transitioned:
                if event.type == pygame.KEYDOWN and (event.key == pygame.K_F11 or
                        (event.key == pygame.K_RETURN and getattr(event, 'mod', 0) & pygame.KMOD_ALT)):
                    self.toggle_fullscreen()
                elif event.type == pygame.KEYDOWN and event.key == pygame.K_F2 and self.progress is not None:
                    from fih.screens.cheats import CheatState
                    if isinstance(self.states.current, CheatState):
                        self.states.pop()
                    else:
                        self.states.push(CheatState(self))
                elif event.type == pygame.KEYDOWN and event.key == pygame.K_F1:
                    from fih.screens.overlays import ControlsState
                    if isinstance(self.states.current, ControlsState):
                        self.states.pop()
                    else:
                        self.states.push(ControlsState(self))
                else:
                    self.states.handle_event(event)
            # Consume transitions one at a time; a second queued Enter must not
            # activate a different screen within the same event batch.
            if not self.running:
                break
            transitioned = transitioned or self.states.current is not previous

    def render(self):
        self.canvas.fill((54, 95, 120))
        self.states.draw(self.canvas)
        window_size = self.window.get_size()
        if (self._present_target is None or self._present_window is not self.window
                or self._present_window_size != window_size):
            view = pygame.Rect(viewport(window_size))
            self._present_window, self._present_window_size = self.window, window_size
            self._present_size, self._present_position = view.size, view.topleft
            bounds = self.window.get_rect()
            self._present_direct = bounds.contains(view)
            self._present_target = (self.window.subsurface(view) if self._present_direct
                                    else pygame.Surface(view.size).convert())
            # Cache the scale destination until the window or mode changes.
            self._present_borders = tuple(rect for rect in (
                pygame.Rect(0, 0, bounds.width, max(0, view.top)),
                pygame.Rect(0, view.bottom, bounds.width, max(0, bounds.bottom-view.bottom)),
                pygame.Rect(0, view.top, max(0, view.left), view.height),
                pygame.Rect(view.right, view.top, max(0, bounds.right-view.right), view.height),
            ) if rect.width and rect.height)
        for border in self._present_borders:
            self.window.fill((37, 39, 42), border)
        pygame.transform.scale(self.canvas, self._present_size, self._present_target)
        if not self._present_direct:
            self.window.blit(self._present_target, self._present_position)
        pygame.display.flip()

    def capture(self, path):
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        pygame.image.save(self.canvas, str(path))

    def run(self, max_frames=None, screenshot=None):
        frames = 0
        while self.running:
            dt = min(self.clock.tick(FPS) / 1000.0, MAX_FRAME_SECONDS)
            self.handle_events(pygame.event.get())
            if not self.running:
                break
            self.states.update(dt)
            self.audio.update()
            self.render()
            frames += 1
            if max_frames is not None and frames >= max_frames:
                self.request_quit()
                if self.running:
                    raise OSError(self.saves.error or "Frame limit reached but progress could not be saved.")
        if screenshot:
            self.capture(screenshot)
        return frames

    def close(self):
        self.audio.stop()
        self._present_target = self._present_window = None
        set_image_loader()
        pygame.quit()
