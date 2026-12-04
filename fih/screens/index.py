"""Regional fish index: real discoveries and actionable undiscovered hints."""
import pygame
from fih.fishing.rules import boss_bite_chance
from fih.screens.economy import EconomyState
from fih.ui.widgets import button
from fih.world.weather import WEATHER_LABELS


class FishIndexState(EconomyState):
    TITLES = {"index": "Fish index"}
    COMPACT_ROWS=True
    ACTION_Y,ACTION_HEIGHT=214,20
    FOOTER_RECT=pygame.Rect(24,238,432,18)

    def __init__(self, app):
        self.region = app.progress.current_region
        self.scope = 'current'
        self.island_list = False
        self.scope_rects = [pygame.Rect(24, 46, 212, 23), pygame.Rect(244, 46, 212, 23)]
        super().__init__(app, "index")
        self.list_top, self.visible_rows = 78, 3
        self.detail_panel_rect = pygame.Rect(236, 78, 220, 128)
        self.detail_rect = pygame.Rect(246, 86, 196, 98)
        self.refresh_description()

    def rebuild(self):
        data, p = self.app.data, self.app.progress
        if self.island_list:
            self.rebuild_islands()
            return
        # Never construct a locked island's fish, sprites or hint text.
        if self.region not in p.unlocked_regions:
            self.scope, self.island_list = 'all', True
            self.rebuild_islands()
            return
        indexed = data.regional_fish(self.region)
        optional = tuple(f for f in data.optional_fish(self.region) if f['id'] in p.discoveries)
        fish = indexed + optional
        found = sum(f["id"] in p.discoveries for f in indexed)
        self.notice = f"{data.levels[self.region]['name']}: {found}/{len(indexed)} discovered"
        for kind in ('secret','trash'):
            count=sum(f['kind']==kind for f in optional)
            if count:self.notice+=f' | {count} {kind}'
        self.rows = []
        for f in fish:
            count = p.discoveries.get(f["id"], 0)
            name = f["name"] if count else "Undiscovered fish"
            source = self.app.assets.icon(f['sprite'], (34, 24))
            if not count:
                silhouette = pygame.mask.from_surface(source).to_surface(setcolor=(69, 51, 46), unsetcolor=(0, 0, 0, 0))
                self.rows.append({'kind': 'index', 'id': f['id'], 'name': name, 'image': silhouette,
                    'status': 'Uncaught', 'description': 'Clue\n' + f['discovery_hint']})
                continue
            secret=f['kind']=='secret'
            novelty=f['kind'] in ('secret','trash')
            bait = 'Any' if novelty else data.baits[f["preferred_bait"]]["name"] if f["preferred_bait"] else "Not needed"
            rod = data.rods[f["required_rod_id"]]["name"] + ' or stronger' if f["required_rod_id"] else "Any owned rod"
            capacity = .01 if novelty else f["weight_min_kg"] if f['kind']=='regular' else f["weight_max_kg"]
            if f['kind'] in ('regular','secret','trash'):
                hint = ('Preferences boost selection weight, never availability. Bonuses stack: '
                        'bait x3, season x2, time x1.5, weather x1.5. '
                        'Other fish in the pool also affect the final chance.')
                if novelty:
                    chance=f['fixed_bite_chance']
                    hint = (f"Optional {f['kind']}: not required for island progress. "
                            'This entry appears only after a catch.\n'
                            f'Fixed bite chance: {chance:.2%}. No bait, rod luck, season, time or weather boosts. '
                            'Any rod: catch weight fits its capacity.')
            else:
                required_rod = data.rods[f['required_rod_id']]
                plain = boss_bite_chance(f, required_rod)
                gate = ("Complete all five regional indices. Enter the Abyss through the Sea Chart." if f['kind'] == 'final_boss' else
                        'Can bite before the index is complete, and can be caught again.')
                hint = (gate + f" Use a rod with at least {capacity:,} kg capacity and cast here. Hook a legendary bite to start the fight.\n"
                        f"Example bite chance with {required_rod['name']}: {plain:.0%}.\n"
                        'Bait x3, season x2, time x1.5 and weather x1.5 multiply bite weight. '
                        'Preferences are bonuses; each cast is a new roll.')
            summary = f"{f['rarity'].title()} | {f['fixed_bite_chance']:.2%} fixed" if novelty else f"{f['rarity'].title()}  |  Catches: {count}"
            spot='Any island / any spot' if f.get('global_catch') else f['spot_id'].replace('_',' ').title()
            weight = f"Up to {f['weight_max_kg']:,} kg (rod capped)" if novelty else f"{f['weight_min_kg']:,}-{f['weight_max_kg']:,} kg"
            capacity_text = 'Fits any rod' if novelty else f'>= {capacity:,} kg'
            description = (summary + '\n' +
                           f"Weight: {weight}\n"
                           f"Resilience: {f['resilience_pct']}% (before equipment)\n"
                           f"Preferred bait: {bait}\nPreferred season: {f['preferred_season'].title()}\n"
                           f"Preferred time: {f['preferred_time'].title()}\nPreferred weather: {'Any' if novelty else WEATHER_LABELS[f['preferred_weather']]}\n"
                           f"Rod: {rod}\nCapacity: {capacity_text}\nSpot: {spot}\n\n"
                           + hint)
            image = source
            self.rows.append({"kind": "index", "id": f["id"], "name": name, "image": image,
                              'rarity': f['rarity'],
                              "status": f"{f['rarity'].title()}" + (' / Optional' if novelty else '') + f" / {count} caught", "description": description})
        self.selected = min(self.selected, max(0, len(self.rows) - 1))
        self.refresh_description()

    def rebuild_islands(self):
        data, p = self.app.data, self.app.progress
        self.rows = []
        for region, level in data.levels.items():
            unlocked = region in p.unlocked_regions
            if unlocked:
                fish = data.regional_fish(region)
                found = sum(f['id'] in p.discoveries for f in fish)
                current = region == p.current_region
                status = f'{found}/{len(fish)} discovered' + (' / Here' if current else '')
                description = (f"{level['name']}\n{found}/{len(fish)} species discovered.\n"
                               + ('Your current island.\n' if current else '')
                               + '\nEnter or Open index to browse.\nBrowsing does not change your island.')
                for kind in ('secret','trash'):
                    count=sum(f['kind']==kind and f['id'] in p.discoveries for f in data.optional_fish(region))
                    if count:description+=f'\n\n{kind.title()} finds: {count} (optional).'
            else:
                status = 'Locked'
                description = '???\n\nComplete your unlocked island indices to discover more islands.'
            self.rows.append({'kind': 'island', 'id': region,
                'name': level['name'] if unlocked else '???', 'locked': not unlocked,
                'image': self.app.assets.icon('assets/ui/icons/book_v2.png' if unlocked else 'assets/ui/icons/question.png', (28, 24)),
                'status': status, 'description': description})
        self.notice = f'{len(p.unlocked_regions)}/{len(data.levels)} islands unlocked'
        self.selected = min(self.selected, max(0, len(self.rows) - 1))
        self.refresh_description()

    def set_scope(self, scope):
        self.scope, self.island_list = scope, scope == 'all'
        self.region = self.app.progress.current_region
        self.selected = list(self.app.data.levels).index(self.region) if self.island_list else 0
        self.rebuild()

    def show_islands(self):
        self.scope, self.island_list = 'all', True
        self.selected = list(self.app.data.levels).index(self.region)
        self.rebuild()

    def activate(self):
        if not self.island_list or not self.rows:
            return
        row = self.rows[self.selected]
        if row['id'] not in self.app.progress.unlocked_regions:
            self.app.audio.play_sfx('locked')
            return
        self.region, self.island_list = row['id'], False
        self.selected = 0
        self.rebuild()

    def action_items(self):
        if self.island_list:
            return [('Open index', self.activate, bool(self.rows) and not self.rows[self.selected]['locked'])]
        return [('Island list' if self.scope == 'all' else 'All islands', self.show_islands, True)]

    def action_buttons(self):
        actions = super().action_buttons()
        rect, _, action, enabled = actions[-1]
        actions[-1] = rect, 'Close / B', action, enabled
        return actions

    def draw_header(self, surface):
        ui = self.app.ui
        ui.label(surface, 'Fish index', (24, 20), ui.heading)
        title = 'All islands' if self.island_list else self.app.data.levels[self.region]['name']
        ui.label(surface, title, (244, 24), ui.small, width=212)
        for rect, scope, label in zip(self.scope_rects, ('current', 'all'), ('Current island', 'All islands')):
            button(surface, rect, label, selected=self.scope == scope, font=ui.body)

    def footer_text(self):
        if self.island_list:
            return self.notice + '\nUp/Down: island   Enter: open   Tab: current island'
        return self.notice + '\nUp/Down: fish   Tab: view   Wheel over details: scroll'

    def handle_event(self, event):
        if event.type == pygame.KEYDOWN and event.key in (pygame.K_1, pygame.K_2, pygame.K_3, pygame.K_i, pygame.K_BACKQUOTE):
            self.app.states.pop()
            if event.key != pygame.K_3:
                self.app.states.current.handle_event(event)
        elif event.type == pygame.KEYDOWN and event.key == pygame.K_b:
            self.app.states.pop()
        elif event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE and self.scope == 'all' and not self.island_list:
            self.show_islands()
        elif event.type == pygame.KEYDOWN and event.key == pygame.K_TAB:
            self.set_scope('all' if self.scope == 'current' else 'current')
        else:
            if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                pos = self.app.logical_mouse(event.pos)
                if pos:
                    for rect, scope in zip(self.scope_rects, ('current', 'all')):
                        if rect.collidepoint(pos):
                            self.set_scope(scope)
                            return
                    # Locked entries may be inspected, but cannot reveal an index.
                    if self.island_list and self.action_buttons()[0][0].collidepoint(pos) and self.rows[self.selected]['locked']:
                        self.app.audio.play_sfx('locked')
                        return
            super().handle_event(event)
