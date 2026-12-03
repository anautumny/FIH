"""Casting and the approved compact V4 vertical reel beside the actual player."""
import pygame
import math

from fih.fishing.session import FishingSession
from fih.core.state import State
from fih.ui.widgets import Menu, MenuItem, panel
from fih.screens.overlays import PauseState, RegionUnlockedState
from fih.world.motion import ease, line_points, cast_flight
from fih.ui.rarity import rarity_color


class FishingState(State):
    transparent = True
    pausable = True
    CATCH_REVEAL_SECONDS = 1.0
    DISCOVERY_RECT = pygame.Rect(146, 94, 188, 88)

    def __init__(self, app, harbor, spot_id):
        super().__init__(app)
        if not harbor.using_rod:
            raise ValueError('Select your rod [1] before casting.')
        self.harbor = harbor
        self.session = FishingSession(app.data, app.progress, spot_id, harbor.time.period)
        self.panel = app.reeling_panel
        self.alerts = self.panel.alerts
        self.bobbers = {state: app.assets.animation(f"assets/fishing/bobber/{state}") for state in ("idle", "bite", "splash")}
        self.splash = app.assets.animation("assets/fishing/effects/water_splash")
        self.rod_visual = app.assets.rod_visual(self.session.rod)
        self.discovery_menu = Menu(app, [MenuItem('Continue', self.finish)], 194, 156, 92, 20)
        self.unlocked_next = None
        self.fish_image = None
        self.shake_held_keys = set()
        self.shake_font = app.assets.font(16)

    def enter(self):
        self.harbor.catch_summary = ()
        self.harbor.catch_summary_image = None
        self.harbor.catch_summary_time = 0.0
        self.harbor.player.fishing_visual=self.rod_visual
        self.harbor.player.fishing_cast_seconds=self.session.CAST_SECONDS
        self.harbor.player.set_action("casting")
        self.app.audio.play_sfx("cast")

    def exit(self):
        self.harbor.player.set_action(None)
        self.harbor.player.fishing_visual=None
        self.harbor.player.stop()

    def suspend(self):
        self.shake_held_keys.clear()

    def resume(self):
        self.shake_held_keys.clear()

    def finish(self):
        if self.app.states.current is not self:
            return
        if self.unlocked_next and not self.app.save_progress():
            return
        self.app.states.pop()
        if self.unlocked_next:
            self.app.states.push(RegionUnlockedState(self.app, self.app.progress.current_region, self.unlocked_next))

    def shake_prompt_rect(self):
        player = self.harbor.player
        rect = player.screen_rect(self.harbor.camera)
        head_top = rect.y + player.sprite.get_bounding_rect().top
        prompt = pygame.Rect(0, 0, 32, 32)
        prompt.midbottom = (max(70, min(410, rect.centerx)), max(104, min(137, head_top - 42)))
        return prompt

    def shake_press(self, key):
        shake=self.session.shake
        attempted=shake.attempted
        self.session.press_shake(key)
        if not attempted and shake.attempted:
            self.app.audio.shake(shake.rating,shake.letter)

    @property
    def showing_catch(self):
        return (self.session.state == "caught" and
                self.harbor.player.action_time < self.CATCH_REVEAL_SECONDS)

    def draw_catch_reveal(self, surface, player_rect, tip):
        """Lift the actual catch from the bobber toward the raised rod."""
        player = self.harbor.player
        progress = min(1.0, max(0.0, player.action_time / self.CATCH_REVEAL_SECONDS))
        eased = 1 - (1 - progress) ** 3
        start = self.water_target(player_rect)
        end = pygame.Vector2(tip) + (player.facing * 4, 18)
        position = start.lerp(end, eased)
        position.x+=math.sin(progress*math.pi*3)*(1-progress)*2
        position.y-=math.sin(progress*math.pi)*6
        rect = self.fish_image.get_rect(center=(round(position.x), round(position.y)))
        # Keep the fish clear of the top HUD and inventory shortcut.
        rect.clamp_ip(pygame.Rect(4, 94, 472, 105))
        pygame.draw.line(surface, (245, 230, 204), tip, rect.midtop)
        surface.blit(self.fish_image, rect)
        return rect

    def handle_event(self, event):
        if self.harbor.handle_status_event(event): return
        if event.type == pygame.KEYUP:
            self.shake_held_keys.discard(event.key)
            return
        if self.session.state == 'shaking' and event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            pos = self.app.logical_mouse(event.pos)
            prompt = self.shake_prompt_rect()
            if pos and pygame.Vector2(pos).distance_squared_to(prompt.center) <= (prompt.width / 2) ** 2:
                self.shake_press(self.session.shake.letter)
            return
        if self.session.state == 'escaped':
            if event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
                self.app.states.push(PauseState(self.app))
            return
        if self.session.state == "caught":
            if self.showing_catch and event.type == pygame.KEYDOWN and event.key == pygame.K_SPACE:
                return  # A reeling key repeat must not hide the newly revealed fish.
            if event.type == pygame.KEYDOWN and event.key in (pygame.K_ESCAPE, pygame.K_SPACE):
                self.finish()
            else:
                self.discovery_menu.handle_event(event)
        elif event.type == pygame.KEYDOWN:
            if event.key == pygame.K_ESCAPE:
                self.app.states.push(PauseState(self.app))
            elif event.key == pygame.K_f and not getattr(event, 'repeat', False):
                if self.session.retrieve():
                    self.harbor.player.set_action('catch_failed')
                    self.app.audio.play_sfx('reel')
            elif self.session.state == 'shaking' and event.key in (pygame.K_q, pygame.K_w, pygame.K_e, pygame.K_r):
                if not getattr(event, 'repeat', False) and event.key not in self.shake_held_keys:
                    self.shake_held_keys.add(event.key)
                    self.shake_press(pygame.key.name(event.key))
            elif event.key == pygame.K_SPACE and self.session.hook():
                self.app.audio.play_sfx("reel")
                if self.session.state == "boss_hooked":
                    from fih.screens.boss import BossState
                    self.app.states.replace(BossState(self.app, self.harbor, self.session.species['id'],
                        catch_probability=self.session.catch_probability))
                else:
                    self.harbor.player.set_action("reeling")

    def update(self, dt):
        self.harbor.update_bait_notice(dt)
        self.harbor.elapsed += dt
        self.harbor.time.advance(dt)
        self.harbor.update_music()
        self.harbor.player.animate(dt)
        held=pygame.key.get_pressed()[pygame.K_SPACE]
        completed_before = tuple(self.app.progress.completed_regions)
        event = self.session.tick(dt, held, self.harbor.time.period)
        if tuple(self.app.progress.completed_regions) != completed_before:
            order = list(self.app.data.levels)
            self.unlocked_next = order[order.index(self.app.progress.current_region)+1]
        if event == 'cancelled':
            self.app.states.pop()
            self.harbor.notify('Cast pulled back.')
            return
        pose = {"shaking": "waiting", "bite": "waiting", "caught": "catch_success", "escaped": "catch_failed", 'retrieving': 'catch_failed'}.get(self.session.state, self.session.state)
        self.harbor.player.set_action(pose)
        if self.session.state=='reeling':
            self.harbor.player.reeling_feedback(self.session.reel,held,dt)
        if event == "bite":
            bait = self.session.bait
            if bait and self.app.progress.bait_quantities.get(bait['id'], 0) == 0:
                self.harbor.notify_bait_depleted(bait['name'])
            self.fish_image = self.app.assets.image(self.session.species["sprite"])
            self.app.audio.bite(self.session.species["rarity"])
            self.app.save_progress()
        elif event in ("splash", "escaped", "caught", "no_bite"):
            if event == "caught":
                self.harbor.record_catch(self.session.species, self.session.catch, self.session.catch_probability)
                self.app.audio.catch(self.session.species["rarity"])
                self.app.save_progress()
            elif event == 'escaped':
                self.app.audio.escape()
            else:
                self.app.audio.play_sfx('splash')
        if self.session.state == 'escaped' and self.harbor.player.action_time >= .6:
            self.app.states.pop()
            self.harbor.notify('No bite. Cast again.' if self.session.empty else 'The fish got away!')
            return
        if (self.session.state == 'caught' and not self.session.new_discovery
                and not self.showing_catch and self.app.states.current is self):
            self.finish()

    def water_target(self,rect):
        return pygame.Vector2(max(8,min(472,rect.centerx+self.harbor.player.facing*72)),self.harbor.player.feet_y+22)

    def bobber_position(self,rect,tip):
        state=self.session.state
        target=self.water_target(rect)
        if state=='casting':
            progress=self.session.timer/self.session.CAST_SECONDS
            if progress<.45:return None
            launch=self.harbor.player.fishing_attachment(self.harbor.camera,action='casting',time=self.session.CAST_SECONDS*.45)[2]
            return cast_flight(launch,target,(progress-.45)/.55)
        if state=='retrieving':
            return target.lerp(tip,ease(self.session.timer/.4))
        timer=self.session.timer
        strength=self.harbor.player.reel_tension if state=='reeling' else .3
        target.x+=math.sin(timer*5)*strength*2
        target.y+=math.sin(timer*2.4)*(1 if state!='bite' else 1.5)
        return target

    def draw(self, surface):
        player = self.harbor.player
        rect = player.screen_rect(self.harbor.camera)
        # The pole is drawn with the actor, before foreground occluders. Its
        # cached attachment is also the source of truth for line endpoints.
        tip=player.fishing_attachment(self.harbor.camera)[2]
        state = self.session.state
        if state == 'escaped' and not self.session.empty:
            # Two recoiling ends and a tiny snap burst; no modal loss screen.
            amount=min(1,player.action_time/.6)
            end=self.water_target(rect)
            gap=pygame.Vector2(tip).lerp(end,.5)
            color=(245,230,204)
            if amount < .65:
                pygame.draw.line(surface,color,tip,pygame.Vector2(tip).lerp(gap,1-amount))
                tail=gap.lerp(end,min(1,.18+amount))
                tail.y+=amount*8
                pygame.draw.line(surface,color,tail,end)
            if amount < .3:
                for dx,dy in ((-3,-2),(3,-2),(0,4)):
                    pygame.draw.line(surface,color,gap+(dx,dy),gap+(dx*2,dy*2))
        if state in ('casting',"shaking", "bite", "reeling", 'retrieving'):
            bob=self.bobber_position(rect,tip)
            splashing = state == "shaking" and self.session.timer < .3
            frames = self.bobbers["splash" if splashing else "bite" if state == "bite" else "idle"]
            if bob is not None:
                sag=5 if state=='casting' else 1 if state=='reeling' else 3
                pygame.draw.lines(surface,(245,230,204),False,line_points(tip,bob,sag))
                surface.blit(frames[int(self.session.timer*3)%len(frames)],(round(bob.x)-8,round(bob.y)-8))
                if splashing:
                    surface.blit(self.splash[min(len(self.splash)-1,int(self.session.timer*10))],(round(bob.x)-12,round(bob.y)-10))
                if state=='shaking' and self.session.timer<.55:
                    radius=3+round(self.session.timer*10)
                    pygame.draw.ellipse(surface,(182,202,183),(round(bob.x)-radius,round(bob.y)+4,radius*2,3),1)
        if state == 'shaking':
            shake, ui = self.session.shake, self.app.ui
            prompt = self.shake_prompt_rect()
            ui.outlined_label(surface, 'Shake', (prompt.centerx, prompt.top - 20), font=ui.prompt, center=True)
            color = (128, 190, 112) if shake.in_perfect_window else (245, 230, 204)
            pygame.draw.circle(surface, (183, 123, 81), prompt.center, 20, 1)
            if not shake.attempted:
                radius=max(15,round(20+12*(1-shake.elapsed/shake.TARGET_TIME)))
                pygame.draw.circle(surface,color,prompt.center,radius,1)
            else:
                pygame.draw.circle(surface,(128,190,112) if shake.rating=='Perfect!' else (228,191,136),prompt.center,20,2)
            pygame.draw.circle(surface, (69, 51, 46), prompt.center, prompt.width // 2)
            pygame.draw.circle(surface, (245, 230, 204) if shake.can_press else (183, 176, 159), prompt.center, prompt.width // 2 - 2)
            ui.label(surface, shake.letter.upper(), prompt.center, self.shake_font, center=True)
            hint = shake.rating if shake.attempted else 'Tap as rings meet'
            ui.outlined_label(surface, hint, (prompt.centerx, prompt.bottom + 20), font=ui.prompt, center=True)
            ui.outlined_label(surface, 'F: pull back', (prompt.centerx, prompt.bottom + 30), font=ui.prompt, center=True)
            self.harbor.draw_status_details(surface)
            self.harbor.draw_bait_notice(surface)
            return
        if state == "bite":
            rarity=self.session.species['rarity']
            alert=self.panel.secret_alert(self.session.timer) if rarity=='secret' else self.alerts[rarity]
            alert_rect = alert.get_rect(midbottom=(rect.centerx, rect.y))
            surface.blit(alert, alert_rect)
        reel_rect = None
        if state == "reeling":
            reel_rect = self.panel.draw(surface, self.session.reel, self.fish_image, rect, player.facing)
        if self.showing_catch:
            self.draw_catch_reveal(surface, rect, tip)
            self.harbor.draw_catch_summary(surface)
            self.harbor.draw_status_details(surface)
            self.harbor.draw_bait_notice(surface)
            return
        if state == 'caught':
            if self.session.new_discovery:
                ui = self.app.ui
                surface.blit(ui.shade, (0, 0))
                panel(surface, self.DISCOVERY_RECT)
                secret=self.session.species['kind']=='secret'
                trash=self.session.species['kind']=='trash'
                ui.label(surface, 'Secret catch!' if secret else 'New find!' if trash else 'New fish!', (240, 108), ui.body, center=True)
                # Center the visible sprite and name as one row. Transparent
                # sprite margins must not create an artificial gap.
                name = self.session.species['name']
                source = self.fish_image.get_bounding_rect()
                name_width = ui.small.size(name)[0]
                left = self.DISCOVERY_RECT.centerx - (source.width + 6 + name_width) // 2
                fish_rect = pygame.Rect(left, 128 - source.height // 2, source.width, source.height)
                surface.blit(self.fish_image, fish_rect, source)
                color=rarity_color(self.session.species['rarity'])
                ui.outlined_label(surface, name, (fish_rect.right + 6 + name_width // 2, 128), ui.small, center=True,color=color)
                entry='New secret entry!' if secret else 'Optional entry!' if trash else 'New to bestiary!'
                rarity=self.session.species['rarity'].title()
                left=240-(ui.prompt.size(rarity)[0]+6+ui.prompt.size(entry)[0])//2
                ui.outlined_label(surface,rarity,(left,142),ui.prompt,color=color)
                ui.label(surface,entry,(left+ui.prompt.size(rarity)[0]+6,142),ui.prompt)
                self.discovery_menu.draw(surface)
            self.harbor.draw_catch_summary(surface)
            return
        hint = {"casting": "Casting...\nF: pull back", "bite": "SPACE: hook the fish!",
                'retrieving': 'Pulling back...',
                "reeling": "SPACE: rise\nRelease: fall\nKeep fish in green"}.get(state)
        if state == 'reeling' and self.session.reel.ready_remaining > 0:
            hint = 'Get ready...\nHold / release SPACE'
        if state == "escaped":
            hint = 'No bite. Cast again.' if self.session.empty else 'The fish got away!'
        if hint:
            ceiling = alert_rect.top - 4 if state == "bite" else None
            if reel_rect is not None:
                side_width = reel_rect.left - 9 if reel_rect.centerx > rect.centerx else 471 - reel_rect.right
                if side_width < 110:
                    hint = "SPACE: hold / release"
                    ceiling = reel_rect.top - 5
                    reel_rect = None
            self.harbor.draw_player_text(surface, hint, avoid=reel_rect, ceiling=ceiling)
        self.harbor.draw_status_details(surface)
        if state not in ('caught', 'escaped'):
            self.harbor.draw_bait_notice(surface)
