"""Caught-fish storage expands upward from the square hotbar."""
import pygame
from fih.fishing.rules import sale_value
from fih.gameplay.inventory import fish_bag_usage,stack_label
from fih.core.state import State
from fih.ui.widgets import panel, slot, button
from fih.gameplay.economy import Economy
from fih.ui.rarity import rarity_color, rarity_strip


class FishInventoryState(State):
    transparent = True
    hide_world_status = True
    PANEL_RECT = pygame.Rect(118, 8, 244, 222)
    CLOSE_RECT = pygame.Rect(331, 14, 20, 16)
    FAVORITE_RECT = pygame.Rect(300,14,24,16)
    HOLD_RECT = pygame.Rect(300,204,51,21)
    PAGE_SIZE = 30
    COLUMNS = 6

    def __init__(self, app, harbor):
        super().__init__(app)
        self.harbor = harbor
        self.selected = next((i for i,catch in enumerate(app.progress.inventory_fish) if catch is harbor.held_catch),0)
        self.service=Economy(app.data,app.progress,app.saves.save)
        self.notice=''
        self.notice_time=0
        self.refresh_catches()

    def refresh_catches(self):
        app=self.app
        self.catches = tuple(app.progress.inventory_fish)
        self.images = tuple(app.assets.icon(app.data.fish[c['fish_id']]['sprite'], (26, 22)) for c in self.catches)
        self.selected=min(self.selected,max(0,len(self.catches)-1))

    def toggle_favorite(self):
        if not self.catches:return
        try:
            self.notice=self.service.toggle_favorite(self.selected)
            self.app.audio.play_sfx('confirm')
        except ValueError:
            self.notice='Could not save favorite. Try again.'
            self.app.audio.play_sfx('locked')
        self.notice_time=3
        self.refresh_catches()
        self.harbor.refresh_hotbar()

    def hold_selected(self):
        if not self.catches:return
        self.harbor.hold_catch(self.catches[self.selected])
        self.app.states.pop()

    def update(self,dt):
        self.notice_time=max(0,self.notice_time-dt)

    @property
    def page(self):
        return self.selected // self.PAGE_SIZE

    @staticmethod
    def fish_slot_rect(index):
        return pygame.Rect(145 + index % 6 * 32, 42 + index // 6 * 32, 30, 30)

    def move(self, delta):
        self.selected = max(0, min(max(0, len(self.catches) - 1), self.selected + delta))

    def handle_event(self, event):
        if event.type == pygame.KEYDOWN:
            key = event.key
            if getattr(event,'repeat',False) and key in (pygame.K_f,pygame.K_RETURN,pygame.K_KP_ENTER):return
            if key in (pygame.K_BACKQUOTE, pygame.K_ESCAPE):
                self.app.states.pop()
            elif key==pygame.K_f:
                self.toggle_favorite()
            elif key in (pygame.K_RETURN,pygame.K_KP_ENTER):
                self.hold_selected()
            elif key in (pygame.K_i, pygame.K_2, pygame.K_b, pygame.K_3, pygame.K_1):
                self.app.states.pop()
                self.harbor.handle_event(event)
            elif key in (pygame.K_LEFT, pygame.K_RIGHT, pygame.K_UP, pygame.K_DOWN, pygame.K_PAGEUP, pygame.K_PAGEDOWN, pygame.K_HOME, pygame.K_END):
                self.move({pygame.K_LEFT: -1, pygame.K_RIGHT: 1, pygame.K_UP: -6, pygame.K_DOWN: 6,
                    pygame.K_PAGEUP: -30, pygame.K_PAGEDOWN: 30, pygame.K_HOME: -len(self.catches), pygame.K_END: len(self.catches)}[key])
        elif event.type == pygame.MOUSEWHEEL:
            self.move(-event.y * 6)
        elif event.type == pygame.MOUSEBUTTONDOWN and event.button in (1,3):
            pos = self.app.logical_mouse(event.pos)
            if not pos: return
            if event.button==1 and self.CLOSE_RECT.collidepoint(pos):
                self.app.states.pop()
                return
            if event.button==1 and self.FAVORITE_RECT.collidepoint(pos):
                self.toggle_favorite()
                return
            if event.button==1 and self.HOLD_RECT.collidepoint(pos):
                self.hold_selected()
                return
            if event.button==1 and self.harbor.inventory_rect.collidepoint(pos) and not self.PANEL_RECT.collidepoint(pos):
                self.app.states.pop()
                return
            for index in range(30):
                actual = self.page * 30 + index
                if self.fish_slot_rect(index).collidepoint(pos) and actual < len(self.catches):
                    self.selected = actual
                    if event.button==3:self.toggle_favorite()
                    return
            if event.button!=1:return
            for index in range(7):
                if self.harbor.hotbar_slot_rect(index).collidepoint(pos):
                    self.app.states.pop()
                    self.harbor.select_slot(index)
                    return

    def draw(self, surface):
        ui = self.app.ui
        panel(surface, self.PANEL_RECT)
        ui.label(surface, 'Inventory ' + fish_bag_usage(self.app.progress), (130, 16), ui.small)
        if len(self.catches) > 30:
            ui.label(surface, f'{self.page + 1}/{(len(self.catches) + 29) // 30}', (264, 18), ui.prompt)
        button(surface, self.CLOSE_RECT, 'X', font=ui.prompt)
        favorite=bool(self.catches) and self.catches[self.selected].get('favorite',False)
        button(surface,self.FAVORITE_RECT,'',selected=favorite,disabled=not self.catches,font=ui.prompt)
        mark=ui.favorite_button_marks[favorite]
        surface.blit(mark,mark.get_rect(center=self.FAVORITE_RECT.center))
        hint=self.notice if self.notice_time else 'Arrows | F: favorite | Enter: hold'
        ui.label(surface,hint,(240,35),ui.prompt,center=True,width=222)
        for index in range(30):
            actual = self.page * 30 + index
            rect = self.fish_slot_rect(index)
            slot(surface, rect, bool(self.catches) and actual == self.selected)
            if actual < len(self.images):
                surface.blit(self.images[actual], self.images[actual].get_rect(center=rect.center))
                fish=self.app.data.fish[self.catches[actual]['fish_id']]
                rarity_strip(surface,rect,fish['rarity'])
                if stack_label(self.catches[actual]):
                    ui.outlined_label(surface,stack_label(self.catches[actual]),(rect.x+3,rect.y+2),ui.micro)
                if self.catches[actual].get('favorite',False):surface.blit(ui.favorite_marks[True],(rect.right-9,rect.y+2))
        held=bool(self.catches) and self.harbor.held_catch is self.catches[self.selected]
        button(surface,self.HOLD_RECT,'Stow' if held else 'Hold',disabled=not self.catches,font=ui.small)
        if self.catches:
            catch = self.catches[self.selected]
            fish = self.app.data.fish[catch['fish_id']]
            color=rarity_color(fish['rarity'])
            name=fish['name']+(f" x{catch['quantity']}" if catch.get('quantity',1)>1 else '')
            ui.outlined_label(surface, name, (130, 204), ui.small, color=color,width=160)
            rarity=fish['rarity'].title()
            ui.outlined_label(surface,rarity,(130,218),ui.prompt,color=color)
            start=130+ui.prompt.size(rarity)[0]+5
            value=f"{sale_value(fish,catch['weight_kg']):,} G" if fish['sellable'] else 'Trophy'
            ui.label(surface, f"| {catch['weight_kg']:.2f} kg | {value}",
                     (start, 218), ui.prompt, width=290-start)
        else:
            ui.label(surface, 'No catches yet', (130, 204), ui.small)
            ui.label(surface, 'Catch fish to fill this bag.', (130, 218), ui.prompt, width=160)
