"""Scrollable inventory, rod shop, separate bait shop and fish-selling interface."""
import pygame

from fih.fishing.rules import sale_value
from fih.gameplay.economy import Economy
from fih.core.state import State
from fih.ui.widgets import ScrollText, button, panel
from fih.gameplay.inventory import fish_bag_usage
from fih.ui.rarity import rarity_color


class EconomyState(State):
    transparent = True
    COMPACT_ROWS=False
    EQUIPMENT_ONLY=False
    ACTION_Y,ACTION_HEIGHT=190,26
    FOOTER_RECT=pygame.Rect(24,225,432,27)
    TITLES = {"inventory": "Inventory", "rods": "Rod shop", "bait": "Bait shop", "sell": "Fish merchant"}

    def __init__(self, app, mode):
        super().__init__(app)
        self.mode, self.selected = mode, 0
        self.service = Economy(app.data, app.progress, app.saves.save)
        self.notice = ""
        self.rows = []
        self.list_top, self.visible_rows = 54, 4
        self.detail_panel_rect = pygame.Rect(232, 54, 224, 129)
        self.detail_rect = pygame.Rect(244, 62, 200, 100)
        self.rebuild()

    def rebuild(self):
        data, p = self.app.data, self.app.progress
        rows = []
        if self.mode in ("inventory", "rods"):
            rods = [data.rods[r] for r in p.owned_rods] if self.mode == "inventory" else sorted((r for r in data.rods.values() if r["level_id"] == p.current_region), key=lambda r: r['tier'])
            for rod in rods:
                missing = self.service.missing_rod_prerequisites(rod['id']) if rod['id'] not in p.owned_rods else ()
                status = "Equipped" if rod["id"] == p.equipped_rod else "Owned" if rod["id"] in p.owned_rods else f"{rod['price_gold']:,} G"
                if missing: status = f"Locked | {rod['price_gold']:,} G"
                requirement = ('Buy first: ' + ', '.join(r['name'] for r in missing) + '\n') if missing else ''
                description = (f"{rod['name']}\n" + requirement + f"Max capacity: {rod['max_kg']:,} kg\n"
                               f"Lure speed: {rod['lure_speed_pct']}% (shorter shake)\nLuck: {rod['luck_pct']}%\n"
                               f"Control: {rod['control_pct']}%\nResilience: {rod['resilience_pct']}%\n"
                               f"Progress speed: +{rod['progress_speed_bonus_pct']}%\n"
                               "Resilience calms fish and protects progress/line.")
                rows.append({"kind": "rod", "id": rod["id"], "name": rod["name"], "sprite": rod["sprite"], "status": status, "description": description, "locked": bool(missing)})
        if self.mode in ("inventory", "sell") and not self.EQUIPMENT_ONLY:
            for index, catch in enumerate(p.inventory_fish):
                fish = data.fish[catch["fish_id"]]
                value = f"{sale_value(fish,catch['weight_kg']):,} G" if fish['sellable'] else 'Trophy - kept'
                trophy_note=(f"Protected trophy | {catch.get('quantity',1)} caught.\nCannot be sold. Hold it from Inventory.\n" if not fish['sellable'] else '')
                rows.append({"kind": "fish", "id": index, "name": fish["name"], "sprite": fish["sprite"],
                             'favorite': catch.get('favorite', False), 'rarity': fish['rarity'],
                             "sellable":fish['sellable'],
                             "status": f"{catch['weight_kg']:.2f} kg  /  {value}",
                             "description": f"{fish['name']}\nRarity: {fish['rarity'].title()}\nWeight: {catch['weight_kg']:.2f} kg\nValue: {value}\n" + trophy_note + ('Favorite: skipped by Sell All.\n' if catch.get('favorite',False) else '') + ("Selling keeps index progress." if self.mode == "sell" else "Sell at a fish merchant.")})
        if self.mode == "bait":
            level = list(data.levels).index(p.current_region) + 1
            for bait in data.baits.values():
                if bait['available_from_level'] > level:
                    continue
                attracted = ', '.join(f['name'] for f in data.indexed_fish if f['id'] in p.discoveries and f['preferred_bait'] == bait['id'])
                attraction = f"Attracts: {attracted}\n" if attracted else ""
                count = p.bait_quantities.get(bait["id"], 0)
                equipped = " [equipped]" if p.equipped_bait == bait["id"] else ""
                rows.append({"kind": "bait", "id": bait["id"], "name": bait["name"], "sprite": bait["sprite"],
                             "status": f"{bait['price_gold']} G  |  Owned {count}{equipped}",
                             "locked": False,
                             "description": f"{bait['name']}{equipped}\nPrice: {bait['price_gold']} G | Owned: {count}\n" +
                                            (f"Resilience: +{bait['resilience_bonus_pct']} points\n" if bait.get('resilience_bonus_pct') else '') +
                                            (f"Control: +{bait['control_bonus_pct']} points\n" if bait.get('control_bonus_pct') else '') +
                                            f"Lure bonus: {bait['lure_speed_bonus_pct']}%\nLuck bonus: {bait['universal_luck_bonus_pct']}%\n" +
                                            ("Calmer fish; less progress/line loss.\n" if bait.get('resilience_bonus_pct') else '') +
                                            ("Wider green control bar.\n" if bait.get('control_bonus_pct') else '') +
                                            attraction + "Preferred fish: 3x weight\nConsumed once per bite.\nSecret odds stay fixed."})
        self.rows = rows
        self.selected = min(self.selected, max(0, len(rows) - 1))
        for row in rows:
            row["image"] = self.app.assets.icon(row["sprite"], (34, 24))
        self.refresh_description()

    def refresh_description(self):
        label = self.rows[self.selected]["description"] if self.rows else "No captured fish yet. Visit a regular fishing spot and press F to cast."
        self.description = ScrollText(label, self.detail_rect, self.app.ui.small)

    def action_items(self):
        row = self.rows[self.selected] if self.rows else None
        p = self.app.progress
        if self.mode == "bait":
            available = bool(row) and not row.get("locked", False)
            price = self.app.data.baits[row["id"]]["price_gold"] if row else 0
            return [("Buy 1", self.activate, available and p.gold >= price),
                    ("Equip", lambda: self.transact(lambda: self.service.equip_bait(row["id"])), bool(row) and p.bait_quantities.get(row["id"], 0) > 0),
                    ("Buy 5", lambda: self.transact(lambda: self.service.buy_bait(row["id"], 5)), available and p.gold >= price * 5),
                    ("No bait", lambda: self.transact(lambda: self.service.equip_bait(None)), p.equipped_bait is not None)]
        if self.mode == "sell":
            eligible=any(self.app.data.fish[c['fish_id']]['sellable'] and not c.get('favorite',False) for c in p.inventory_fish)
            return [("Sell fish", self.activate, bool(row) and row.get('sellable',False)), ("Sell all", self.request_sell_all, eligible)]
        if row and row["kind"] == "rod":
            owned = row["id"] in p.owned_rods
            equipped = row["id"] == p.equipped_rod
            available = owned or self.service.rod_purchase_issue(row['id']) is None
            return [("Equipped" if equipped else "Equip rod" if owned else "Buy rod", self.activate, available and not equipped)]
        return [("Equip rod", self.activate, False)]

    def action_buttons(self):
        actions = self.action_items() + [("Back", self.app.states.pop, True)]
        width = (432 - 8 * (len(actions) - 1)) // len(actions)
        return [(pygame.Rect(24 + i * (width + 8), self.ACTION_Y, width, self.ACTION_HEIGHT), label, action, enabled)
                for i, (label, action, enabled) in enumerate(actions)]

    def list_start(self):
        return min(max(0, self.selected - self.visible_rows + 1), max(0, len(self.rows) - self.visible_rows))

    def transact(self, action):
        try:
            self.notice = action()
            self.app.audio.play_sfx("sell" if self.mode == "sell" else "buy")
            self.rebuild()
        except ValueError as exc:
            self.notice = str(exc)
            self.app.audio.play_sfx("locked")
        if self.mode=='sell':
            for state in self.app.states.stack:
                if hasattr(state,'refresh_hotbar'):state.refresh_hotbar()

    def request_sell_all(self):
        from fih.screens.sale_confirmation import SellAllConfirmState
        try:
            quote=self.service.sell_quote()
        except ValueError as exc:
            self.notice=str(exc)
            self.app.audio.play_sfx('locked')
            return
        self.app.states.push(SellAllConfirmState(self.app,self,quote))

    def activate(self):
        if not self.rows:
            return
        row = self.rows[self.selected]
        if row["kind"] == "rod":
            self.transact(lambda: self.service.buy_rod(row["id"]) if self.mode == "rods" else self.service.equip_rod(row["id"]))
        elif row["kind"] == "bait":
            self.transact(lambda: self.service.buy_bait(row["id"]))
        elif self.mode == "sell":
            self.transact(lambda: self.service.sell(row["id"]))

    def unavailable_message(self, label):
        if self.mode=='sell' and not self.app.progress.inventory_fish:
            return 'No catches to sell.'
        if self.mode == 'rods' and self.rows:
            return self.service.rod_purchase_issue(self.rows[self.selected]['id']) or 'This rod is already equipped.'
        if self.mode == 'bait' and self.rows:
            if label in ('Buy 1', 'Buy 5'):
                return self.service.bait_purchase_issue(self.rows[self.selected]['id'], 5 if label == 'Buy 5' else 1)
            if label == 'Equip':
                return 'Unavailable: buy this bait before equipping it.'
            if label == 'No bait':
                return 'Unavailable: no bait is equipped.'
        if self.mode=='sell' and label=='Sell all':
            return 'All catches are favorites. Unfavorite one in Inventory first.'
        return "Unavailable: check your gold, ownership or region."

    def handle_event(self, event):
        if event.type == pygame.KEYDOWN:
            # S is navigation in general menus but sells the entire bag here.
            # All transaction shortcuts must require a fresh physical press.
            if getattr(event, 'repeat', False) and event.key not in (
                    pygame.K_UP, pygame.K_DOWN, pygame.K_LEFT, pygame.K_RIGHT,
                    pygame.K_PAGEUP, pygame.K_PAGEDOWN, pygame.K_HOME, pygame.K_END):
                return
            if event.key == pygame.K_ESCAPE or self.mode == "inventory" and event.key == pygame.K_i:
                self.app.states.pop()
            elif event.key in (pygame.K_UP, pygame.K_DOWN, pygame.K_PAGEUP, pygame.K_PAGEDOWN, pygame.K_HOME, pygame.K_END):
                delta = {pygame.K_UP: -1, pygame.K_DOWN: 1, pygame.K_PAGEUP: -self.visible_rows, pygame.K_PAGEDOWN: self.visible_rows,
                         pygame.K_HOME: -len(self.rows), pygame.K_END: len(self.rows)}[event.key]
                self.selected = max(0, min(max(0, len(self.rows) - 1), self.selected + delta))
                self.notice = ''
                if self.rows: self.refresh_description()
            elif event.key in (pygame.K_LEFT, pygame.K_RIGHT):
                self.description.scroll(-3 if event.key == pygame.K_LEFT else 3)
            elif event.key in (pygame.K_RETURN, pygame.K_KP_ENTER):
                self.activate()
            elif self.mode == "sell" and event.key == pygame.K_s:
                self.request_sell_all()
            elif self.mode == "bait":
                if event.key == pygame.K_u:
                    self.transact(lambda: self.service.equip_bait(None))
                elif self.rows and event.key == pygame.K_SPACE:
                    self.transact(lambda: self.service.equip_bait(self.rows[self.selected]["id"]))
                elif self.rows and event.key == pygame.K_x:
                    self.transact(lambda: self.service.buy_bait(self.rows[self.selected]["id"], 5))
        elif event.type == pygame.MOUSEWHEEL:
            pos = self.app.logical_mouse(pygame.mouse.get_pos())
            if pos and self.detail_panel_rect.collidepoint(pos):
                self.description.scroll(-event.y * 3)
            elif self.rows:
                self.selected = max(0, min(len(self.rows) - 1, self.selected - event.y))
                self.notice = ''
                self.refresh_description()
        elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            pos = self.app.logical_mouse(event.pos)
            if pos:
                for rect, label, action, enabled in self.action_buttons():
                    if rect.collidepoint(pos):
                        if enabled:
                            action()
                        else:
                            self.notice = self.unavailable_message(label)
                            self.app.audio.play_sfx("locked")
                        return
                if self.description.click_scrollbar(pos): return
                start = self.list_start()
                for i in range(self.visible_rows):
                    if pygame.Rect(24, self.list_top + i * 33, 200, 30).collidepoint(pos) and start + i < len(self.rows):
                        self.selected = start + i
                        self.notice = ''
                        self.refresh_description()

    def draw_header(self, surface):
        ui = self.app.ui
        ui.label(surface, self.TITLES[self.mode], (24, 20), ui.heading, width=270)
        gold = f"{self.app.progress.gold:,} G"
        ui.label(surface, gold, (max(324, 456 - ui.body.size(gold)[0]), 24), width=132)
        if self.mode == 'sell':
            label = f'Inventory: {fish_bag_usage(self.app.progress)} fish'
        else:
            label = f"Item {self.selected + 1} of {len(self.rows)}" if self.rows else "No items"
        ui.label(surface, label, (24, 40), ui.small)
        ui.label(surface, "Details", (244, 40), ui.small)

    def footer_text(self):
        if self.mode == 'index': return self.notice + '\nUp/Down: fish. Tab: region. Wheel over details to scroll.'
        if self.mode == 'bait' and self.rows and not self.notice:
            issue = self.service.bait_purchase_issue(self.rows[self.selected]['id'])
            if issue: return issue
        if self.mode == 'rods' and self.rows and not self.notice:
            issue = self.service.rod_purchase_issue(self.rows[self.selected]['id'])
            if issue: return issue
        return self.notice or 'Up/Down or wheel: select. Enter: use. Scroll over details to read more.'

    def draw(self, surface):
        ui = self.app.ui
        surface.blit(ui.shade, (0, 0))
        panel(surface, (12, 10, 456, 250))
        self.draw_header(surface)
        start = self.list_start()
        for index, row in enumerate(self.rows[start:start + self.visible_rows], start):
            y = self.list_top + (index - start) * 33
            rect = pygame.Rect(24, y, 200, 30)
            button(surface, rect, "", selected=index == self.selected, disabled=row.get("locked", False), font=ui.body)
            if row.get('locked') and index == self.selected:
                pygame.draw.rect(surface, (245, 199, 95), rect.inflate(-4, -4), 1)
            surface.blit(row["image"], row["image"].get_rect(center=(45, y + 15)))
            if row.get('rarity'):
                color=rarity_color(row['rarity'])
                pygame.draw.rect(surface,color,(rect.left+2,y+4,2,22))
                ui.outlined_label(surface,row['name'],(70,y+1),ui.small if self.COMPACT_ROWS else ui.body,width=146,color=color)
                if self.mode=='index':
                    ui.outlined_label(surface,row['status'],(70,y+17),ui.prompt,width=146,color=color)
                else:
                    ui.label(surface,row['status'],(70,y+17),ui.small,width=146)
            else:
                ui.label(surface, row["name"], (70, y + 1), ui.small if self.COMPACT_ROWS else ui.body, width=146)
                ui.label(surface, row["status"], (70, y + 17), ui.prompt if self.COMPACT_ROWS else ui.small, width=146)
            if row.get('favorite'):
                surface.blit(ui.favorite_marks[True],(rect.right-11,rect.top+3))
        if self.COMPACT_ROWS and self.rows:
            ui.label(surface,f'{self.selected+1} / {len(self.rows)}  |  Up/Down or wheel', (24,190),ui.prompt,width=202)
        panel(surface, self.detail_panel_rect)
        self.description.draw(surface)
        if self.description.max_offset:
            ui.label(surface, "More: wheel or Left/Right", (244, self.detail_panel_rect.bottom - 16), ui.small, width=200)
        for rect, label, action, enabled in self.action_buttons():
            button(surface, rect, label, disabled=not enabled, font=ui.small if self.COMPACT_ROWS else ui.body)
        ui.paragraph(surface, self.footer_text(), self.FOOTER_RECT, ui.prompt if self.COMPACT_ROWS else ui.small)
