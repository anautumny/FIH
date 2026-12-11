"""Shared deterministic, frame-rate independent vertical fishing logic (no Pygame)."""
from dataclasses import dataclass, field
import random
import math

TRACK_HEIGHT = 124
READY_SECONDS = 1.0
RARITY_ACTIVITY = {'common': 1.15, 'uncommon': 1.3, 'rare': 1.45, 'epic': 1.6, 'legendary': 1.75}
RARITY_TURN_FREQUENCY = {'common': 1.15, 'uncommon': 1.35, 'rare': 1.6, 'epic': 1.85, 'legendary': 2.1}
RARITY_ACTIVITY['secret']=1.75
RARITY_TURN_FREQUENCY['secret']=2.1
RARITY_ACTIVITY['trash']=.9
RARITY_TURN_FREQUENCY['trash']=.9


def progress_speed_penalty(fish):
    return max(0, min(90, fish.get('progress_speed_penalty_pct', 0)))


def net_progress_speed(fish, rod=None):
    bonus = max(0, min(30, (rod or {}).get('progress_speed_bonus_pct', 0)))
    return bonus - progress_speed_penalty(fish)


def progress_gain(fish, rod=None):
    difficulty = max(1, min(10, fish.get('difficulty', 1)))
    return max(12, 24 - .9 * difficulty) * (1 + net_progress_speed(fish, rod) / 100)


def remaining_resilience(rod, fish):
    """A fixed fish stat minus the combined rod and bait resilience points."""
    fish_resilience = min(90, max(0, fish.get('resilience_pct', 50)))
    return max(0, fish_resilience - min(100, max(0, rod['resilience_pct'])))


def uses_boss_movement(fish):
    return fish.get('boss_encounter') or fish.get('kind') in ('regional_boss', 'final_boss')


def resilience_factor(rod, fish):
    # Ordinary catches need a readable swim even when the rod fully calms them.
    minimum = .02 if uses_boss_movement(fish) else .68
    return minimum + (1 - minimum) * remaining_resilience(rod, fish) / 100


def movement_factor(rod, fish):
    return RARITY_ACTIVITY.get(fish.get('rarity', 'common'), 1.0) * resilience_factor(rod, fish)


def turn_frequency_factor(rod, fish):
    remaining = remaining_resilience(rod, fish) / 100
    rarity = fish.get('rarity', 'common')
    minimum = .15 if uses_boss_movement(fish) else .75
    return RARITY_TURN_FREQUENCY.get(rarity, 1.0) * (minimum + (1 - minimum) * remaining)


def control_height(rod, track_height=TRACK_HEIGHT):
    control = min(100, max(0, rod['control_pct']))
    return track_height * (.20 + .14 * control / 100)


def progress_loss(base, rod):
    return base * (1 - min(90, max(0, rod['resilience_pct'])) / 100)


def panel_position(player_rect, facing, viewport=(480,270), size=(30,168)):
    """Screen-space rect tuple, aligned beside player, clamped to viewport."""
    x,y,w,h = player_rect; pw,ph=size; vw,vh=viewport
    right=x+w+8; left=x-pw-8
    px=right if facing>=0 else left
    if px<0 or px+pw>vw: px=left if facing>=0 else right
    return (max(0,min(vw-pw,px)),max(0,min(vh-ph,y+h-ph)),pw,ph)


@dataclass
class Reeling:
    rod: dict
    fish: dict
    rng: random.Random = field(default_factory=random.Random)
    progress: float = 30.0
    fish_y: float = 62.0
    bar_y: float = 62.0
    velocity: float = 0.0
    elapsed: float = 0.0
    target_y: float = 62.0
    change_in: float = 0.0
    state: str = 'active'
    ready_remaining: float = READY_SECONDS
    fish_velocity: float = 0.0
    control_acceleration: float = 0.0
    movement_mode: str = 'cruise'
    speed_multiplier: float = 1.0
    response_multiplier: float = 1.0

    @property
    def bar_height(self):
        return control_height(self.rod) * (.95 if self.fish.get('boss_encounter') else 1)
    @property
    def inside(self): return abs(self.fish_y-self.bar_y) <= self.bar_height/2

    def tick(self, dt, held):
        if self.state != 'active': return self.state
        # Substep long frames, avoid physics tunneling.
        remaining=max(0,min(dt,.25))
        if self.ready_remaining > 0:
            paused = min(remaining, self.ready_remaining)
            self.ready_remaining = max(0.0, self.ready_remaining - paused)
            remaining -= paused
        while remaining>1e-9 and self.state=='active':
            step=min(remaining,1/120); remaining-=step; self._step(step,held)
        return self.state

    def choose_movement(self, difficulty, pattern, interval):
        """Vary intent, tempo and distance per segment, without fixed alternation."""
        modes = ('cruise', 'drift', 'burst', 'feint', 'pause')
        boss = uses_boss_movement(self.fish)
        resilience = remaining_resilience(self.rod, self.fish)
        pressure = resilience / 90
        calmness = max(0, 1 - resilience / 40)
        pause_weight = 1 + (24 if boss else 2) * calmness**2
        if self.movement_mode == 'pause' or (not boss and self.elapsed <= 1 / 120):
            pause_weight = 0
        self.movement_mode = self.rng.choices(modes,
            (5, 3, .3 + difficulty * .25 * pressure,
             max(0, difficulty - 2) * .3 * pressure, pause_weight))[0]
        mode = self.movement_mode
        self.speed_multiplier = self.rng.uniform(*{
            'cruise': (.8, 1.15), 'drift': (.35, .65), 'burst': (1.2, 1.55),
            'feint': (.65, 1.05), 'pause': (0, 0)}[mode])
        self.response_multiplier = self.rng.uniform(.75, 1.25)
        self.change_in = max(.18, interval * self.rng.uniform(.55, 1.65) *
                             (.55 if mode in ('burst', 'feint', 'pause') else 1))
        if not boss:
            self.change_in = min(1.8, self.change_in)
        if mode == 'pause':
            if boss:
                self.change_in = self.rng.uniform(1.4, 3.0) * (1 + 1.5 * calmness)
            else:
                self.change_in = self.rng.uniform(.22, .42) * (1 + .5 * calmness)
            self.fish_velocity = 0
            self.target_y = self.fish_y
            return
        if mode == 'feint':
            direction = -1 if self.fish_velocity > 0 else 1
            target = self.fish_y + direction * self.rng.uniform(8, 24)
        elif (pattern == 'hover' and mode != 'burst') or mode == 'drift':
            target = self.fish_y + self.rng.uniform(-32, 32)
        elif pattern == 'sink' and self.rng.random() < .6:
            target = self.rng.uniform(55, TRACK_HEIGHT - 6)
        elif mode == 'burst' and self.rng.random() < .6:
            target = self.rng.uniform(6, 38) if self.fish_y > TRACK_HEIGHT / 2 else self.rng.uniform(86, TRACK_HEIGHT - 6)
        else:
            target = self.rng.uniform(6, TRACK_HEIGHT - 6)
        target = max(6, min(TRACK_HEIGHT - 6, target))
        if not boss and abs(target - self.fish_y) < 12:
            # Give short swims enough room to show on the pixel-art meter.
            target = self.fish_y + math.copysign(12, target - self.fish_y)
            if not 6 <= target <= TRACK_HEIGHT - 6:
                target = 2 * self.fish_y - target
        distance = (3 if boss else 22) + resilience * 2
        self.target_y = max(self.fish_y - distance, min(self.fish_y + distance, target))

    def _step(self,dt,held):
        self.elapsed+=dt; self.change_in-=dt
        d=max(1,min(10,self.fish.get('difficulty',1)))
        activity = RARITY_ACTIVITY.get(self.fish.get('rarity', 'common'), 1.0)
        pattern=self.fish.get('movement_pattern','smooth')
        motion = resilience_factor(self.rod, self.fish)
        interval=self.fish.get('direction_change_seconds',max(.35,1.8-.12*d)) / turn_frequency_factor(self.rod, self.fish)
        if self.change_in<=0:
            self.choose_movement(d, pattern, interval)
        # Cap the unmodified burst first so resilience always slows it, even
        # when a difficult fish would otherwise saturate the speed limit.
        speed=min(130, self.fish.get('swim_speed_px_s',20+6*d) * activity * self.speed_multiplier) * motion
        delta=self.target_y-self.fish_y
        response = {'smooth': 10, 'hover': 8, 'sink': 10, 'zigzag': 14, 'dart': 20}.get(pattern, 10)
        response *= self.response_multiplier
        desired_velocity = max(-speed, min(speed, delta * 8))
        self.fish_velocity += (desired_velocity - self.fish_velocity) * (1 - math.exp(-response * dt))
        self.fish_y += self.fish_velocity * dt
        if self.fish_y <= 6 or self.fish_y >= 118:
            self.fish_y = max(6, min(118, self.fish_y))
            self.fish_velocity = 0
        desired_acceleration = -540 if held else 410
        self.control_acceleration += (desired_acceleration - self.control_acceleration) * (1 - math.exp(-30 * dt))
        self.velocity=max(-145,min(145,self.velocity+self.control_acceleration*dt))
        half=self.bar_height/2
        distance = self.bar_y - half if self.velocity < 0 else TRACK_HEIGHT - half - self.bar_y
        edge_speed = math.sqrt(2 * 650 * max(0, distance))
        self.velocity = math.copysign(min(abs(self.velocity), edge_speed), self.velocity)
        self.bar_y+=self.velocity*dt
        if self.bar_y<=half: self.bar_y=half; self.velocity=max(0,self.velocity)
        if self.bar_y>=TRACK_HEIGHT-half: self.bar_y=TRACK_HEIGHT-half; self.velocity=min(0,self.velocity)
        gain=progress_gain(self.fish,self.rod)
        loss=progress_loss(15+1.1*d,self.rod)
        self.progress=max(0,min(100,self.progress+(gain if self.inside else -loss)*dt))
        if self.progress>=100:self.state='caught'
        elif self.progress<=0:self.state='escaped'
