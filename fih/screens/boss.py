"""Legendary encounters with original artwork and the shared battle rules."""
import pygame
import math

from fih.bosses.encounter import Encounter, WIDTH, HEIGHT
from fih.gameplay.progression import Progression
from fih.core.state import State
from fih.ui.widgets import Menu, MenuItem, panel
from fih.ui.components import progress
from fih.screens.overlays import PauseState, RegionUnlockedState
from fih.ui.rarity import rarity_color
from fih.fishing.rules import baited_rod


class BossState(State):
    pausable = True

    def __init__(self, app, harbor, boss_id, *, catch_probability=None, bait=None):
        super().__init__(app)
        self.harbor, self.boss_id = harbor, boss_id
        self.catch_probability = catch_probability
        self.boss = app.data.bosses[boss_id]
        self.encounter = Encounter(self.boss, rod=baited_rod(app.data.rods[app.progress.equipped_rod], bait))
        self.progression = Progression(app.data, app.progress, app.saves.save)
        self.panel = app.reeling_panel
        self.fish = app.assets.image(app.data.fish[boss_id]["sprite"])
        manifest = app.assets.json('data/manifests/boss_manifest.json')
        self.hook = app.assets.image(manifest["shared"]["hook"])
        self.arena = app.assets.image(manifest["shared"]["arena"])
        self.animations = [{state: tuple(app.assets.image(path) for path in frames)
                            for state, frames in phase["animations"].items()} for phase in self.boss["phases"]]
        self.projectiles = {}
        for boss in app.data.bosses.values():
            for key, path in boss["projectiles"].items():
                self.projectiles[key] = app.assets.image(path)
        self.elapsed = 0.0
        self.clip_time = 0.0
        self._clip_key = (1,'attack')
        self.rewarded = self.award_attempted = False
        self.unlocked_next = None
        self.notice = ""
        self.capture_started = False
        self.show_ending = False
        self.menu = Menu(app, [MenuItem("Save catch", self.confirm)], 150, 195, 180, 24)

    def enter(self):
        self.app.audio.stop_ambience()
        self.app.audio.play_music("final_boss" if self.boss_id == "abyssal_serpent" else "boss_battle")

    def exit(self):
        self.harbor.music_period = None
        if not (self.rewarded and self.boss_id == "abyssal_serpent"):
            self.harbor.update_music()

    def award(self):
        if self.rewarded:
            return
        self.award_attempted = True
        try:
            region = self.app.progress.current_region
            completed_before = region in self.app.progress.completed_regions
            first_ending = self.boss_id == 'abyssal_serpent' and not self.app.progress.ending_seen
            self.progression.capture_boss(self.boss_id, repeat=True)
            self.show_ending = first_ending
            if not completed_before and region in self.app.progress.completed_regions:
                order = list(self.app.data.levels)
                self.unlocked_next = order[order.index(region)+1]
            self.rewarded = True
            if self.catch_probability is not None and self.app.display_settings.boss_notifications:
                species = self.app.data.fish[self.boss_id]
                self.harbor.record_catch(species, {'weight_kg': species['weight_max_kg']}, self.catch_probability)
            self.app.audio.catch("legendary")
        except ValueError as exc:
            self.notice = str(exc)

    def prepare_save(self):
        if self.encounter.state == "captured" and not self.rewarded:
            self.award()
            return self.rewarded
        return True

    def confirm(self):
        e = self.encounter
        if e.state == "captured" and not self.capture_started:
            if not self.rewarded:
                self.award()
                if not self.rewarded: return
            self.capture_started = True
            prefs = self.app.display_settings
            if prefs.boss_animations or prefs.boss_notifications:
                from fih.screens.capture import BossCaptureState
                self.app.states.replace(BossCaptureState(self.app, self.harbor, self.boss_id,
                    self.animations[-1]['captured'], self.after_capture))
            else:
                self.app.states.pop()
                self.after_capture()

    def after_capture(self):
        self.harbor.update_music()
        if self.show_ending:
            from fih.screens.ending import EndingState
            self.app.states.push(EndingState(self.app))
        elif self.unlocked_next and self.app.display_settings.boss_notifications:
            self.app.states.push(RegionUnlockedState(self.app, self.app.progress.current_region, self.unlocked_next))

    def handle_event(self, event):
        if event.type == pygame.KEYDOWN:
            if event.key == pygame.K_q:
                if self.encounter.state == "captured":
                    self.confirm()
                else:
                    self.app.states.pop()
            elif event.key == pygame.K_ESCAPE:
                self.app.states.push(PauseState(self.app))
            elif self.encounter.state == "captured":
                self.menu.handle_event(event)
        elif self.encounter.state == "captured":
            self.menu.handle_event(event)

    def update(self, dt):
        self.harbor.update_bait_notice(dt)
        self.elapsed += dt
        self.harbor.time.advance(dt)
        keys = pygame.key.get_pressed()
        mx = int(keys[pygame.K_d] or keys[pygame.K_RIGHT]) - int(keys[pygame.K_a] or keys[pygame.K_LEFT])
        my = int(keys[pygame.K_s] or keys[pygame.K_DOWN]) - int(keys[pygame.K_w] or keys[pygame.K_UP])
        e = self.encounter
        old = (e.state, e.line, e.phase)
        e.tick(dt, mx, my, keys[pygame.K_SPACE])
        clip_key=(e.phase,'captured' if e.state=='captured' else 'attack' if e.state=='attack' else 'idle')
        if clip_key!=self._clip_key:
            self._clip_key=clip_key
            self.clip_time=0.0
        else:
            self.clip_time+=dt
        if e.line < old[1]: self.app.audio.play_sfx("reel_miss")
        if old[0] == "reel" and e.state in ("attack", "captured") and e.line == old[1]: self.app.audio.play_sfx("reel_success")
        if e.state == 'escaped':
            self.app.audio.escape()
            self.app.states.pop()
            self.harbor.notify('The fish got away!\nCast again to hook it.')
            return
        if e.phase != old[2]: self.app.audio.play_sfx("phase_change")
        if e.state == "reel" and old[0] != "reel": self.app.audio.play_sfx("reel")
        if e.state == "captured" and not self.award_attempted:
            self.award()
        if e.state == 'captured' and self.rewarded:
            self.confirm()

    def centered(self, surface, image, position):
        surface.blit(image, image.get_rect(center=(round(position[0]), round(position[1]))))

    def draw(self, surface):
        ui, e = self.app.ui, self.encounter
        self.app.world.draw(surface, self.elapsed, self.harbor.camera, phase=self.harbor.scene_phase,
                            clock=self.harbor.environment_clock)
        surface.blit(ui.shade, (0, 0))
        panel(surface, (7, 7, 466, 48))
        ui.label(surface, self.boss["name"], (16, 13), ui.body, width=294)
        phase = f'Phase {e.phase}'
        if e.state == 'attack':
            phase += f' | Dodge {max(0, math.ceil(e.duration-e.elapsed))}s'
        ui.label(surface, phase, (318, 17), ui.small, width=145)
        ui.label(surface, f"Resistance {round(e.resistance)}%", (16, 33), ui.small)
        ui.label(surface, f"Line durability {round(e.line)}%", (302, 33), ui.small)
        progress(surface, (16, 44, 165, 7), e.resistance / self.boss["resistance_max"], "resistance")
        progress(surface, (302, 44, 161, 7), e.line / self.boss["line_max"], "durability")
        state = "captured" if e.state == "captured" else "attack" if e.state == "attack" else "idle"
        frames = self.animations[e.phase - 1][state]
        self.centered(surface, frames[int(self.clip_time * self.boss["fps"][state]) % len(frames)], (240, 87))
        surface.blit(self.arena, (20, 120))
        arena = pygame.Rect(22, 122, WIDTH, HEIGHT)
        if e.state == "attack":
            electric_hint = None
            old_clip = surface.get_clip()
            surface.set_clip(arena)
            for kind, coordinates in e.hazards():
                if kind in ("safe", "warn_rect", "spike_rect", "charge_rect"):
                    x, y, w, h = coordinates
                    rect = pygame.Rect(arena.x + x, arena.y + y, w, h)
                    pygame.draw.rect(surface, {"safe": "#74966d", "warn_rect": "#ad8066", "spike_rect": "#bc6b50", "charge_rect": "#bc6b50"}[kind], rect, 2 if kind in ("safe", "warn_rect") else 0)
                    if kind in ("spike_rect", "charge_rect"):
                        self.centered(surface, self.projectiles["coral_spike" if kind == "spike_rect" else "shark_shadow"], rect.center)
                elif kind in ("drop", "orb", "wave"):
                    self.centered(surface, self.projectiles[{"drop": "water_drop", "orb": "abyss_orb", "wave": "abyss_wave"}[kind]], (arena.x + coordinates[0], arena.y + coordinates[1]))
                elif kind in ("ring", "pulse_warn"):
                    x, y, radius = coordinates
                    pygame.draw.circle(surface, "#c5b9e2" if kind == "ring" else "#777da5", (round(arena.x + x), round(arena.y + y)), max(1, round(radius)), 2)
                elif kind in ("stop", "move", "warn_stop", "warn_move"):
                    stop = kind.endswith("stop")
                    color = "#639acf" if stop else "#efb94e"
                    pygame.draw.rect(surface, color, arena, 3)
                    self.centered(surface, self.projectiles["blue_electricity" if stop else "orange_electricity"], (arena.x + 18, arena.y + 20))
                    electric_hint = ("Ready: " if kind.startswith("warn") else "") + ("STOP" if stop else "MOVE")
            if e.invulnerable <= 0 or int(e.invulnerable * 12) % 2:
                self.centered(surface, self.hook, (arena.x + e.x, arena.y + e.y))
            surface.set_clip(old_clip)
            if electric_hint:
                panel(surface, (22, 80, 144, 26), dark=True)
                ui.label(surface, electric_hint, (30, 86), width=128, color=(245, 230, 204))
            instruction = self.boss["instruction"] if self.boss_id != "abyssal_serpent" else ("Phase 1: dodge droplets and expanding rings." if e.phase == 1 else "Phase 2: watch for electricity, charges and coral tiles.")
            ui.label(surface, instruction, (12, 237), ui.small, width=456, color=(245, 230, 204))
        elif e.state == "reel":
            self.panel.draw(surface, e.reeling, self.fish, position=(432, 65))
            ui.label(surface, "Get ready..." if e.reeling.ready_remaining > 0 else "REEL! Follow the fish.", (86, 151), ui.heading, color=(245, 230, 204))
            ui.label(surface, "Hold Space to rise. Release to fall.", (86, 176), color=(245, 230, 204))
            ui.label(surface, "Fill the meter to reduce resistance.", (86, 195), color=(245, 230, 204))
        else:
            panel(surface, (78, 85, 324, 141))
            ui.outlined_label(surface, "Legendary captured!", (240, 105), ui.heading, center=True,color=rarity_color('legendary'))
            ui.paragraph(surface, self.notice or 'Saving your trophy...', (100, 129, 280, 56))
            self.menu.draw(surface)
        ui.label(surface, "WASD / arrows: hook   Space: reel   Esc: pause   Q: leave", (12, 257), ui.small, width=456, color=(245, 230, 204))
        self.harbor.draw_bait_notice(surface, compact=True)
