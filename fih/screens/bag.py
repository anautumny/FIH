"""Owned rods and bait, separate from the expanded fish inventory."""
import pygame
from fih.screens.economy import EconomyState
from fih.ui.widgets import button


class BagState(EconomyState):
    TABS = ('rods', 'bait')
    COMPACT_ROWS=True
    EQUIPMENT_ONLY=True
    ACTION_Y,ACTION_HEIGHT=214,20
    FOOTER_RECT=pygame.Rect(24,238,432,18)

    def __init__(self, app):
        self.tab = 'rods'
        self.tab_rects = [pygame.Rect(24 + index * 220, 49, 212, 23) for index in range(2)]
        super().__init__(app, 'inventory')
        self.list_top, self.visible_rows = 80, 3
        self.detail_panel_rect = pygame.Rect(236, 80, 220, 126)
        self.detail_rect = pygame.Rect(246, 88, 196, 96)
        self.selected = next((i for i, row in enumerate(self.rows) if row['id'] == app.progress.equipped_rod), 0)
        self.refresh_description()

    def rebuild(self):
        p, data = self.app.progress, self.app.data
        if self.tab == 'bait':
            self.rows = []
            for bait_id, count in p.bait_quantities.items():
                if count <= 0: continue
                bait = data.baits[bait_id]
                self.rows.append({'kind': 'bait', 'id': bait_id, 'name': bait['name'],
                    'image': self.app.assets.icon(bait['sprite'], (34, 24)),
                    'status': f'Owned {count}' + (' / Equipped' if p.equipped_bait == bait_id else ''),
                    'description': f"{bait['name']}\nOwned: {count}\n" +
                                   (f"Resilience: +{bait['resilience_bonus_pct']} points\n" if bait.get('resilience_bonus_pct') else '') +
                                   (f"Control: +{bait['control_bonus_pct']} points\n" if bait.get('control_bonus_pct') else '') +
                                   f"Lure bonus: {bait['lure_speed_bonus_pct']}%\nLuck bonus: {bait['universal_luck_bonus_pct']}%\n" +
                                   ("Calmer fish; less progress/line loss.\n" if bait.get('resilience_bonus_pct') else '') +
                                   ("Wider green control bar.\n" if bait.get('control_bonus_pct') else '') +
                                   "Consumed once on a bite.\nSecret odds stay fixed."})
        else:
            super().rebuild()
            self.rows = [row for row in self.rows if row['kind'] == 'rod']
        self.selected = min(self.selected, max(0, len(self.rows) - 1))
        self.refresh_description()

    def refresh_description(self):
        from fih.ui.widgets import ScrollText
        if self.rows:
            row = self.rows[self.selected]
            label = row['description']
            if row['kind'] == 'rod':
                label = label.split('\n', 1)[-1].replace(' (shorter shake)','')
                label = label.replace('Resilience calms fish and protects progress/line.',
                                      'Resilience calms fish.\nControl widens your bar.')
            self.description = ScrollText(label, self.detail_rect, self.app.ui.small)
        else:
            message = 'No owned bait. Buy some at a rod merchant.' if self.tab == 'bait' else 'No owned rods available.'
            self.description = ScrollText(message, self.detail_rect, self.app.ui.small)

    def activate(self):
        if not self.rows: return
        row = self.rows[self.selected]
        if row['kind'] == 'rod': self.transact(lambda: self.service.equip_rod(row['id']))
        elif row['kind'] == 'bait': self.transact(lambda: self.service.equip_bait(row['id']))

    def action_items(self):
        p = self.app.progress
        row = self.rows[self.selected] if self.rows else None
        if self.tab == 'rods':
            return [('Equipped' if row and row['id']==p.equipped_rod else 'Equip rod', self.activate, bool(row) and row['id'] != p.equipped_rod)]
        if self.tab == 'bait':
            return [('Equip bait', self.activate, bool(row) and row['id'] != p.equipped_bait),
                    ('No bait', lambda: self.transact(lambda: self.service.equip_bait(None)), p.equipped_bait is not None)]
        return []

    def switch_tab(self, tab):
        self.tab, self.selected, self.notice = tab, 0, ''
        self.rebuild()
        equipped = self.app.progress.equipped_rod if tab == 'rods' else self.app.progress.equipped_bait if tab == 'bait' else None
        self.selected = next((i for i, row in enumerate(self.rows) if row['id'] == equipped), 0)
        self.refresh_description()

    def handle_event(self, event):
        if event.type == pygame.KEYDOWN and event.key in (pygame.K_1, pygame.K_2, pygame.K_3, pygame.K_b, pygame.K_BACKQUOTE):
            self.app.states.pop()
            if event.key != pygame.K_2:
                self.app.states.current.handle_event(event)
            return
        if event.type == pygame.KEYDOWN and event.key == pygame.K_TAB:
            self.switch_tab(self.TABS[(self.TABS.index(self.tab) + 1) % len(self.TABS)])
            return
        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            pos = self.app.logical_mouse(event.pos)
            if pos:
                for tab, rect in zip(self.TABS, self.tab_rects):
                    if rect.collidepoint(pos):
                        self.switch_tab(tab)
                        return
        super().handle_event(event)

    def draw_header(self, surface):
        ui, p, data = self.app.ui, self.app.progress, self.app.data
        ui.label(surface, 'Bag', (24, 20), ui.heading)
        rod = data.rods[p.equipped_rod]['name'] if p.equipped_rod else 'No rod equipped'
        ui.label(surface, 'Rod: ' + rod, (100, 17), ui.small, width=220)
        bait = data.baits[p.equipped_bait]['name'] if p.equipped_bait else 'No bait'
        ui.label(surface, 'Bait: ' + bait, (100, 31), ui.small, width=220)
        for tab, rect in zip(self.TABS, self.tab_rects):
            button(surface, rect, tab.title(), selected=tab == self.tab, font=ui.body)

    def footer_text(self):
        if self.notice:
            return self.notice
        return 'Tab: category   Enter: equip   2 / Esc: close\n`: fish inventory   1: hold rod   3: index'

