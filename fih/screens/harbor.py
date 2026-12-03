"""Regional exploration, NPC interactions and access to fishing/equipment/index."""
import pygame
from math import ceil

from fih.core.state import State
from fih.ui.widgets import panel, slot, button
from fih.world.player import Player
from fih.screens.dialogue import DialogueState
from fih.screens.overlays import PauseState
from fih.world.clock import WorldClock
from fih.gameplay.inventory import fish_bag_full, full_bag_message,stack_label
from fih.ui.rarity import rarity_color, rarity_strip


class HarborState(State):
    pausable = True
    REGION_HUD_RECT = pygame.Rect(7, 7, 132, 32)
    MENU_RECT = pygame.Rect(211, 10, 58, 24)
    SEASON_ICON_RECT = pygame.Rect(416, 240, 20, 20)
    WEATHER_ICON_RECT = pygame.Rect(436, 240, 20, 20)
    TIME_ICON_RECT = pygame.Rect(456, 240, 20, 20)
    STATUS_TIP_RECT = pygame.Rect(282, 177, 191, 52)
    HOTBAR_RECT = pygame.Rect(118, 230, 244, 40)
    BAIT_NOTICE_RECT = pygame.Rect(7, 245, 104, 20)
    CATCH_SUMMARY_RECT = pygame.Rect(24, 46, 432, 16)
    INVENTORY_LABEL = "`: Inventory"
    def __init__(self, app, *, start_empty_handed=False):
        super().__init__(app)
        self.elapsed = 0.0
        self.notice = "A/D: move   1: hold rod   F1: help" if start_empty_handed else "A/D: move   E: talk   F1: help"
        self.notice_time = 7.0
        self.selected_slot = -1 if start_empty_handed else 0
        self.held_catch = None
        self.camera = 0
        self.inventory_rect = pygame.Rect(0, 0, app.ui.micro.size(self.INVENTORY_LABEL)[0] + 8, 10)
        self.inventory_rect.center = (240, 224)
        self.status_detail = 0
        self.bait_notice = ''
        self.bait_notice_time = 0.0
        self.catch_summary = ()
        self.catch_summary_image = None
        self.catch_summary_time = 0.0

    def record_catch(self, species, catch, probability):
        self.catch_summary = (species['name'], f"{catch['weight_kg']:.2f} kg", species['rarity'].title(), f'{probability:.2%}')
        self.catch_summary_image = self.app.assets.fitted(species['sprite'], (18, 10))
        self.catch_summary_time = 7.0

    def draw_catch_summary(self, surface):
        if self.catch_summary_time <= 0 or not self.catch_summary or self.catch_summary_image is None:
            return
        ui = self.app.ui
        name, weight, rarity, chance = self.catch_summary
        parts = (name, self.catch_summary_image, weight, rarity, chance)
        widths = [ui.prompt.size(part)[0] if isinstance(part, str) else part.get_width() for part in parts]
        x = self.CATCH_SUMMARY_RECT.centerx - (sum(widths) + 6 * (len(parts) - 1)) // 2
        y = self.CATCH_SUMMARY_RECT.centery
        for index,(part, width) in enumerate(zip(parts, widths)):
            if isinstance(part, str):
                ui.outlined_label(surface, part, (x + width // 2, y), ui.prompt, center=True,
                    color=rarity_color(rarity) if index in (0,3) else (245,230,204))
            else:
                surface.blit(part, part.get_rect(midleft=(x, y)))
            x += width + 6

    @property
    def bait_label(self):
        p = self.app.progress
        bait = p.equipped_bait
        count = p.bait_quantities.get(bait, 0)
        return f"Bait: {self.app.data.baits[bait]['name']} x{count}" if bait and count > 0 else ''

    @property
    def bait_label_rect(self):
        if not self.bait_label:
            return pygame.Rect(240, 213, 0, 0)
        rect = pygame.Rect(0, 0, *self.app.ui.bait.size(self.bait_label)).inflate(2, 2)
        rect.center = (240, 213)
        return rect

    def notify_bait_depleted(self, name):
        self.bait_notice = f'Out of {name}!'
        self.bait_notice_time = 4.0

    def update_bait_notice(self, dt):
        self.bait_notice_time = max(0.0, self.bait_notice_time - max(0.0, dt))

    def draw_bait_notice(self, surface, compact=False):
        if self.bait_notice_time <= 0:
            return
        ui = self.app.ui
        rect = pygame.Rect(8, 58, 120, 18) if compact else self.BAIT_NOTICE_RECT
        panel(surface, rect)
        ui.label(surface, self.bait_notice, rect.center, ui.prompt if compact else ui.micro, center=True, width=rect.width - 16)

    @staticmethod
    def hotbar_slot_rect(index):
        return pygame.Rect(122 + index * 34, 234, 32, 32)

    def draw_player_text(self, surface, message, avoid=None, ceiling=None):
        rect = self.player.screen_rect(self.camera)
        head_top = rect.y + self.player.sprite.get_bounding_rect().top
        bounds = pygame.Rect(4, 47, 472, 158)
        if avoid is not None:
            left = pygame.Rect(4, 47, max(0, avoid.left - 9), 158)
            right = pygame.Rect(avoid.right + 5, 47, max(0, 471 - avoid.right), 158)
            preferred = left if avoid.centerx > rect.centerx else right
            bounds = preferred if preferred.width >= 110 else max((left, right), key=lambda area: area.width)
        if ceiling is not None:
            bounds.height = min(bounds.bottom, ceiling) - bounds.top
        return self.app.ui.world_text(surface, message, (rect.centerx, head_top - 8), bounds)

    def open_inventory(self):
        from fih.screens.fish_inventory import FishInventoryState
        self.app.states.push(FishInventoryState(self.app, self))

    def open_bag(self):
        from fih.screens.bag import BagState
        self.app.states.push(BagState(self.app))

    def open_index(self):
        from fih.screens.index import FishIndexState
        self.app.states.push(FishIndexState(self.app))

    @property
    def using_rod(self):
        p = self.app.progress
        return self.held_catch is None and self.selected_slot == 0 and p.equipped_rod in p.owned_rods

    def sync_held_rod(self):
        rod = self.app.data.rods[self.app.progress.equipped_rod] if self.using_rod else None
        self.player.set_held_rod(rod)
        fish=self.app.data.fish[self.held_catch['fish_id']] if self.held_catch is not None else None
        self.player.set_held_fish(fish)

    def hold_catch(self, catch):
        if not any(item is catch for item in self.app.progress.inventory_fish):
            return
        self.held_catch=None if self.held_catch is catch else catch
        self.selected_slot=-1
        self.refresh_hotbar()

    def select_slot(self, index):
        if index == 1:
            self.open_bag()
        elif index == 2:
            self.open_index()
        elif 0 <= index < len(self.hotbar) and self.hotbar[index] is not None:
            if self.hotbar[index][0]=='fish':
                self.hold_catch(self.app.progress.inventory_fish[self.hotbar[index][1]])
                return
            self.held_catch=None
            self.selected_slot = -1 if self.selected_slot == index else index
            self.sync_held_rod()
        elif index == 0:
            self.notify('Equip a rod in Bag [2] before casting.')

    def enter(self):
        p = self.app.progress
        self.app.world = self.app.get_world(p.current_region)
        self.time = WorldClock(p)
        bounds = self.app.world.map["walk_bounds"]
        self.player = Player(self.app.assets, p.character, max(bounds[0], min(bounds[1], p.player_x)),
                             self.app.world.map["ground_y"])
        p.player_x = self.player.x
        self.camera = self.app.world.camera_for(self.player.x)
        self.coin_icon = self.app.assets.image("assets/ui/icons/coin.png", (10, 10))
        self.music_period = None
        self.update_music()
        self.refresh_hotbar()

    def resume(self):
        self.player.stop()
        changed = self._displayed_rod != self.app.progress.equipped_rod
        if changed:
            self.held_catch=None
            self.selected_slot = 0 if self.app.progress.equipped_rod else -1
        self.refresh_hotbar()
        if self.app.progress.equipped_rod is None:
            self.notify('No rod equipped.\n2: Bag - equip a rod.')

    def refresh_hotbar(self):
        p, data = self.app.progress, self.app.data
        # Slot 1 belongs to the equipped rod; other owned rods stay in the Bag.
        rod = p.equipped_rod
        self.hotbar = [("rod", rod, self.app.assets.icon(data.rods[rod]["sprite"], (20, 20))) if rod else None]
        self.hotbar += [('bag', None, self.app.assets.icon('assets/ui/icons/backpack_v2.png', (20, 20))),
                        ('index', None, self.app.assets.icon('assets/ui/icons/book_v2.png', (20, 20)))]
        for index in range(max(0, len(p.inventory_fish) - 4), len(p.inventory_fish)):
            catch = p.inventory_fish[index]
            self.hotbar.append(("fish", index, self.app.assets.icon(data.fish[catch["fish_id"]]["sprite"], (26, 16))))
        if self.held_catch is not None:
            held_index=next((i for i,catch in enumerate(p.inventory_fish) if catch is self.held_catch),None)
            if held_index is None:
                self.held_catch=None
                self.selected_slot=-1
            else:
                self.selected_slot=next((i for i,item in enumerate(self.hotbar)
                    if item and item[0]=='fish' and item[1]==held_index),-1)
        if self.selected_slot >= len(self.hotbar) or self.selected_slot == 0 and rod is None:
            self.selected_slot = 0 if rod else -1
        self._displayed_rod = rod
        self.sync_held_rod()

    def handle_status_event(self, event):
        if event.type == pygame.KEYDOWN and event.key == pygame.K_h:
            self.status_detail = (self.status_detail + 1) % 4
            return True
        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            pos = self.app.logical_mouse(event.pos)
            if pos and self.MENU_RECT.collidepoint(pos):
                self.app.states.push(PauseState(self.app))
                return True
            if pos and self.TIME_ICON_RECT.collidepoint(pos):
                self.status_detail = 0 if self.status_detail == 1 else 1
                return True
            if pos and self.WEATHER_ICON_RECT.collidepoint(pos):
                self.status_detail = 0 if self.status_detail == 2 else 2
                return True
            if pos and self.SEASON_ICON_RECT.collidepoint(pos):
                self.status_detail = 0 if self.status_detail == 3 else 3
                return True
        return False

    def update_music(self):
        key = (self.time.period, self.app.progress.current_region, self.time.weather)
        if self.music_period != key:
            region = self.app.data.levels[self.app.progress.current_region]
            track = region["name"].lower().replace(" ", "_")
            self.app.audio.play_music("night" if self.time.period == "night" else track if track != "the_abyss" else "final_boss")
            ambient = ("waterfall" if self.app.progress.current_region == "level_04" else
                       "night_crickets" if self.time.period == "night" and self.time.weather not in ('drizzle', 'storm', 'thunder') and self.app.progress.current_region in ("level_01", "level_03") else
                       "birds" if self.app.progress.current_region == "level_03" and self.time.weather in ('clear', 'cloudy') else "ocean_waves")
            self.app.audio.play_ambience(ambient)
            self.music_period = key

    def suspend(self):
        self.player.stop()

    def handle_event(self, event):
        if self.handle_status_event(event): return
        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            pos = self.app.logical_mouse(event.pos)
            if pos and self.inventory_rect.collidepoint(pos):
                self.open_inventory()
            elif pos:
                for index in range(7):
                    if self.hotbar_slot_rect(index).collidepoint(pos):
                        self.select_slot(index)
                        break
            return
        if event.type != pygame.KEYDOWN:
            return
        if getattr(event, 'repeat', False) and (event.key == pygame.K_f or pygame.K_1 <= event.key <= pygame.K_7):
            return
        if event.key == pygame.K_ESCAPE:
            self.app.states.push(PauseState(self.app))
        elif event.key == pygame.K_m:
            from fih.screens.sea_chart import SeaChartState
            self.app.states.push(SeaChartState(self.app))
        elif event.key == pygame.K_e:
            npc = self.app.world.nearest_npc(self.player.x)
            if npc:
                region = self.app.data.levels[self.app.progress.current_region]
                boss = self.app.data.fish[region["boss_id"]]
                messages = {
                    "guide": ("Harbor guide", f"Catch all {sum(f['kind']=='regular' for f in self.app.data.regional_fish(region['id']))} indexed regular fish.\n"
                              f"Use {self.app.data.rods[boss['required_rod_id']]['name']} or stronger.\nCast at the legendary spot.\n"
                              "The legend can bite before your index is full.\n"
                              "Hook a legendary bite to start the fight.\nB: clues. Preferences boost chances."),
                    "rod_shop": ("Rod merchant", "Stronger rods support heavier catches. Control enlarges the green bar. Resilience calms fish movement and protects progress and the line. Choose rods or optional bait below."),
                    "sell_fish": ("Fish merchant", "Fish prices vary with weight. Heavier catches of the same species sell for more. Selling will preserve "
                                  "your index discoveries. Choose Sell fish to trade your catches."),
                }
                self.app.states.push(DialogueState(self.app, npc["id"], *messages[npc["interaction"]]))
            else:
                self.notify("Move closer to a guide or merchant to talk.")
        elif event.key == pygame.K_f:
            if self.app.progress.equipped_rod is None:
                self.notify('Equip a rod in Bag [2] before casting.')
                return
            if not self.using_rod:
                self.notify('1: Hold your rod before casting.')
                return
            if fish_bag_full(self.app.progress):
                self.notify(full_bag_message(self.app.progress))
                return
            zone = self.app.world.fishing_zone(self.player.x)
            if zone:
                from fih.screens.fishing import FishingState
                try:
                    self.app.states.push(FishingState(self.app, self, zone["id"]))
                except ValueError as exc:
                    self.notify(str(exc))
            else:
                self.notify("Walk to a marked fishing spot.")
        elif event.key == pygame.K_t:
            self.time.skip()
            self.update_music()
            self.app.save_progress()
        elif event.key == pygame.K_n:
            self.time.skip_phase()
            self.update_music()
            self.app.save_progress()
        elif event.key == pygame.K_i:
            self.open_bag()
        elif event.key == pygame.K_BACKQUOTE:
            self.open_inventory()
        elif event.key == pygame.K_b:
            self.open_index()
        elif pygame.K_1 <= event.key <= pygame.K_7:
            self.select_slot(event.key - pygame.K_1)

    def notify(self, message):
        self.notice, self.notice_time = message, 4.0

    def update(self, dt):
        self.catch_summary_time = max(0.0, self.catch_summary_time - max(0.0, dt))
        self.update_bait_notice(dt)
        self.elapsed += dt
        self.time.advance(dt)
        self.update_music()
        self.notice_time = max(0, self.notice_time - dt)
        keys = pygame.key.get_pressed()
        direction = int(keys[pygame.K_d] or keys[pygame.K_RIGHT]) - int(keys[pygame.K_a] or keys[pygame.K_LEFT])
        self.player.update(dt, direction, self.app.world.map["walk_bounds"])
        self.camera = self.app.world.camera_for(self.player.x)
        self.app.progress.player_x = self.player.x

    def draw(self, surface):
        self.app.world.draw(surface, self.elapsed, self.camera, self.player, self.scene_phase,
                            clock=self.environment_clock)
        self.draw_hud(surface)
        if self.app.states.current is not self:
            return
        npc = self.app.world.nearest_npc(self.player.x)
        zone = self.app.world.fishing_zone(self.player.x)
        if self.notice_time:
            hint = self.notice
        elif npc:
            hint = "E: Talk to " + npc["id"].replace("_", " ")
        elif zone:
            if fish_bag_full(self.app.progress):
                hint = full_bag_message(self.app.progress)
            elif not self.using_rod:
                hint = '1: Hold rod' if self.app.progress.equipped_rod else '2: Bag - equip a rod'
            elif zone["kind"] == "legendary":
                from fih.gameplay.progression import Progression
                boss = self.app.data.fish[self.app.data.levels[self.app.progress.current_region]['boss_id']]
                if Progression(self.app.data, self.app.progress, self.app.saves.save).boss_ready(boss['id'], zone['id'], self.time.period):
                    hint = "F: Cast\nSomething powerful stirs here\nB: Fish clues"
                else:
                    hint = "F: Cast"
            else:
                hint = "F: Cast"
                from fih.gameplay.progression import Progression
                boss = self.app.data.fish[self.app.data.levels[self.app.progress.current_region]['boss_id']]
                if Progression(self.app.data, self.app.progress, self.app.saves.save).boss_ready(boss['id'], boss['spot_id'], self.time.period):
                    boss_zone = next((z for z in self.app.world.map['fishing_zones'] if z['id'] == boss['spot_id']), None)
                    if boss_zone:
                        direction = 'right' if self.player.x < boss_zone['x_min'] else 'left'
                        hint += '\nBoss waters: farther ' + direction
        else:
            hint = "A/D: move   E: talk   B: index   M: chart   F1: help"
        self.draw_player_text(surface, hint)
        self.draw_status_details(surface)
        self.draw_bait_notice(surface)

    @property
    def scene_phase(self):
        return self.time.phase

    @property
    def environment_clock(self):
        return None if self.app.progress.current_region == 'final_boss' else self.time

    @staticmethod
    def hud_gold(gold):
        for amount, suffix in ((10**12, 'T'), (10**9, 'B'), (10**6, 'M')):
            if gold >= amount:
                whole, remainder = divmod(gold, amount)
                return f'{whole:,}.{remainder * 10 // amount}{suffix} G'
        return f'{gold:,} G'

    def draw_status_hud(self, surface):
        ui, p = self.app.ui, self.app.progress
        local_fish = self.app.data.regional_fish(p.current_region)
        discovered = sum(f["id"] in p.discoveries for f in local_fish)
        panel(surface, self.REGION_HUD_RECT)
        secondary = (52, 37, 31)
        ui.label(surface, self.app.world.map['name'], (14, 11), ui.small, width=118)
        level = list(self.app.data.levels).index(p.current_region) + 1
        ui.label(surface, f'Level {level}', (14, 27), ui.prompt, color=secondary)
        index_text = f'Index {discovered}/{len(local_fish)}'
        ui.label(surface, index_text, (132 - ui.prompt.size(index_text)[0], 27), ui.prompt, color=secondary)

        button(surface, self.MENU_RECT, 'Menu', font=ui.body)
        day = f'Day {p.day}'
        ui.outlined_label(surface, day, (466 - ui.small.size(day)[0], 10), font=ui.small)
        gold = self.hud_gold(p.gold)
        gold_left = 466 - ui.body.size(gold)[0]
        surface.blit(self.coin_icon, (gold_left - 15, 29))
        ui.outlined_label(surface, gold, (gold_left, 27), font=ui.body)

        weather_icon = ui.status_icons.weather[self.time.weather]
        time_icon = ui.status_icons.moon if self.scene_phase in ('night', 'predawn') else ui.status_icons.sun
        for rect, icon in (
                (self.SEASON_ICON_RECT, ui.status_icons.seasons[self.time.season]),
                (self.WEATHER_ICON_RECT, weather_icon),
                (self.TIME_ICON_RECT, time_icon)):
            surface.blit(icon, icon.get_rect(center=rect.center))

    def status_tip_rect(self, avoid=None):
        rect = self.STATUS_TIP_RECT.copy()
        if avoid is not None and rect.colliderect(avoid):
            rect.left = 7
        return rect

    def draw_status_details(self, surface):
        active = self.app.states.current
        if active is not self:
            session = getattr(active, 'session', None)
            if getattr(active, 'harbor', None) is not self or session is None or session.state in ('caught', 'escaped'):
                return
        pos = self.app.logical_mouse(pygame.mouse.get_pos())
        mode = self.status_detail
        if pos and self.TIME_ICON_RECT.collidepoint(pos): mode = 1
        elif pos and self.WEATHER_ICON_RECT.collidepoint(pos): mode = 2
        elif pos and self.SEASON_ICON_RECT.collidepoint(pos): mode = 3
        if not mode: return
        ui, p = self.app.ui, self.app.progress
        rect = self.status_tip_rect(getattr(active, 'reel_bounds', None))
        panel(surface, rect)
        if mode == 1:
            hour, minute = divmod(int(p.time_minutes), 60)
            title = f'{hour:02}:{minute:02} - {self.scene_phase.title()}'
            lines = (('The Abyss', 'Perpetual night') if self.environment_clock is None else
                     ('Next phase', f'In {self._timer(self.time.phase_seconds_remaining)} real time'))
        elif mode == 2:
            title = 'Still waters' if self.environment_clock is None else self.time.weather_label
            lines = ('The Abyss' if self.environment_clock is None else self.time.season.title() + ' season',
                     'Calm waters' if self.environment_clock is None else f'Next update in {self._timer(self.time.weather_seconds_remaining)}')
        else:
            title = self.time.season.title() + (' / Fall' if self.time.season == 'autumn' else '')
            days, minutes = divmod(ceil(self.time.season_minutes_remaining), 1440)
            hours, minutes = divmod(minutes, 60)
            lines = (f'Next: {self.time.next_season.title()}', f'In {days}d {hours}h {minutes}m (game time)')
        ui.label(surface, title, (rect.left+10, rect.top+7), ui.small, width=160)
        ui.label(surface, 'H', (rect.right-14, rect.top+8), ui.caption)
        for index, line in enumerate(lines): ui.label(surface, line, (rect.left+10, rect.top+25 + index * 13), ui.caption, width=171)

    @staticmethod
    def _timer(seconds):
        seconds = max(0, int(seconds))
        return f'{seconds // 60:02}:{seconds % 60:02}'

    def draw_hud(self, surface):
        ui = self.app.ui
        if not any(getattr(state,'hide_world_status',False) for state in self.app.states.stack):
            self.draw_status_hud(surface)
        panel(surface, self.HOTBAR_RECT, dark=True)
        for index in range(7):
            rect = self.hotbar_slot_rect(index)
            slot(surface, rect, index == self.selected_slot)
            if index < len(self.hotbar) and self.hotbar[index] is not None:
                image = self.hotbar[index][2]
                surface.blit(image, image.get_rect(center=(rect.centerx, rect.y + (19 if self.hotbar[index][0]=='fish' else 20))))
            ui.label(surface, str(index + 1), (rect.x + 3, rect.y + 1), ui.prompt)
            if index<len(self.hotbar) and self.hotbar[index] is not None and self.hotbar[index][0]=='fish':
                catch_index=self.hotbar[index][1]
                if catch_index<len(self.app.progress.inventory_fish):
                    species=self.app.data.fish[self.app.progress.inventory_fish[catch_index]['fish_id']]
                    rarity_strip(surface,rect,species['rarity'])
                    label=stack_label(self.app.progress.inventory_fish[catch_index])
                    if label:ui.outlined_label(surface,label,(rect.x+10,rect.y+2),ui.micro,width=12)
                if catch_index<len(self.app.progress.inventory_fish) and self.app.progress.inventory_fish[catch_index].get('favorite',False):
                    surface.blit(ui.favorite_marks[True],(rect.right-9,rect.y+2))
        ui.outlined_label(surface, self.INVENTORY_LABEL, self.inventory_rect.center, font=ui.micro, center=True,
                          color=(245, 230, 204) if self.app.states.current is self else (183, 176, 159))
        if self.bait_label:
            ui.outlined_label(surface, self.bait_label, self.bait_label_rect.center, font=ui.bait, center=True)
        if self.app.states.current is self:
            self.draw_catch_summary(surface)
