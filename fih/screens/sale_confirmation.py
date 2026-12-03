"""Review a fixed Sell All quote; only an explicit confirmation sells catches."""
import pygame
from fih.core.state import State
from fih.ui.widgets import Menu, MenuItem, panel


class SellAllConfirmState(State):
    transparent = True
    PANEL_RECT = pygame.Rect(84,62,312,145)

    def __init__(self, app, shop, quote):
        super().__init__(app)
        self.shop, self.quote = shop, quote
        self.resolved = False
        self.menu = Menu(app, [MenuItem('Cancel',self.cancel),MenuItem('Sell all',self.confirm)],102,176,126,22)
        self.menu.rects[1].topleft = (252,176)

    def cancel(self):
        if not self.resolved and self.app.states.current is self:
            self.resolved = True
            self.app.states.pop()

    def confirm(self):
        if self.resolved or self.app.states.current is not self:
            return
        self.resolved = True
        self.app.states.pop()
        self.shop.transact(lambda: self.shop.service.sell_all(self.quote))

    def handle_event(self,event):
        if event.type == pygame.KEYDOWN:
            if getattr(event,'repeat',False): return
            if event.key == pygame.K_ESCAPE:
                self.cancel()
                return
            if event.key in (pygame.K_LEFT,pygame.K_RIGHT):
                self.menu.move(-1 if event.key==pygame.K_LEFT else 1)
                return
        self.menu.handle_event(event)

    def draw(self,surface):
        ui, quote = self.app.ui, self.quote
        surface.blit(ui.shade,(0,0))
        panel(surface,self.PANEL_RECT)
        ui.label(surface,'Sell all catches?',(240,82),ui.heading,center=True,width=284)
        kept=f"{quote.protected_count} favorite{'s' if quote.protected_count!=1 else ''} kept"
        if quote.trophy_count:kept=f'{quote.protected_count} protected kept'
        ui.label(surface,f'{quote.count} to sell | {kept}',(240,110),ui.small,center=True,width=284)
        ui.label(surface,f'You earn {quote.gold:,} G',(240,134),ui.body,center=True,width=284)
        ui.label(surface,f'Gold: {self.app.progress.gold:,} -> {self.app.progress.gold+quote.gold:,}',(240,154),ui.small,center=True,width=284)
        self.menu.draw(surface)
