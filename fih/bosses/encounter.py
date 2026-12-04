"""Pure-Python encounter state and attack rules. No Pygame dependency."""
from __future__ import annotations
from dataclasses import dataclass, field, replace
import math
import random
from fih.fishing.reeling import Reeling

WIDTH, HEIGHT = 436, 108
ATTACK_BEATS = 6


@dataclass(frozen=True)
class AttackPlan:
    drops: tuple
    safe_cells: tuple
    pulse_centers: tuple
    electric_rules: tuple
    charge_lanes: tuple
    patterns: tuple
    beat_lengths: tuple = (1.6,) * ATTACK_BEATS
    pulse_speeds: tuple = (100,) * ATTACK_BEATS
    rain_speed: float = 100
    aim_offsets: tuple = ()

    def beat_at(self, t):
        start = 0.0
        for index, length in enumerate(self.beat_lengths):
            if t < start + length or index == len(self.beat_lengths) - 1:
                return index, (t - start) * 1.6 / length
            start += length


def nearest_cell(x, y):
    return min(3, max(0, int(x / 109))) + 4 * min(2, max(0, int(y / 36)))


def varied_choices(rng, choices, count):
    """Allow occasional doubles without long runs or a fixed alternating loop."""
    result = []
    for _ in range(count):
        available = [value for value in choices if len(result) < 2 or
                     result[-2:] != [value, value]]
        result.append(rng.choice(available))
    return tuple(result)

@dataclass
class Encounter:
    boss: dict
    resistance: int = 100
    line: float = 100
    round: int = 0
    state: str = 'attack'
    elapsed: float = 0
    x: float = WIDTH / 2
    y: float = HEIGHT / 2
    invulnerable: float = 0
    reeling: Reeling | None = None
    rod: dict | None = None
    rng: random.Random = field(default_factory=random.Random, repr=False)
    _plan: AttackPlan | None = field(default=None, init=False, repr=False)
    _plan_key: tuple | None = field(default=None, init=False, repr=False)
    _phase_one_history: list = field(default_factory=list, init=False, repr=False)
    _grid_entry: tuple | None = field(default=None, init=False, repr=False)

    def __post_init__(self):
        self.rod = self.rod or self.boss
        self.resistance = self.boss.get('resistance_max', 100)
        self.line = self.boss.get('line_max', 100)
        self.attack_plan

    @property
    def phase(self):
        return 2 if self.boss['id']=='abyssal_serpent' and self.resistance<=self.boss.get('resistance_max',100)*self.boss.get('phase_threshold_pct',50)/100 else 1

    @property
    def attack_plan(self):
        key = self.round, self.phase
        if key == self._plan_key:
            return self._plan
        previous = self._plan
        safe = [nearest_cell(self.x, self.y)]
        for _ in range(ATTACK_BEATS-1):
            cell = safe[-1]
            neighbors = [candidate for candidate in range(12)
                         if abs(candidate % 4 - cell % 4) + abs(candidate // 4 - cell // 4) == 1]
            if len(safe) > 1:
                neighbors = [candidate for candidate in neighbors if candidate != safe[-2]]
            safe.append(self.rng.choice(neighbors))
        i=self.boss['id']
        if i=='abyssal_serpent':
            if self.phase == 1:
                choices = ['rain', 'pulse']
                if len(self._phase_one_history) >= 2 and len(set(self._phase_one_history[-2:])) == 1:
                    choices.remove(self._phase_one_history[-1])
                patterns = (self.rng.choice(choices),)
                self._phase_one_history.append(patterns[0])
            else:
                from itertools import permutations
                choices = list(permutations(('electric', 'charge', 'grid')))
                if previous and len(previous.patterns) >= 3:
                    choices = [p for p in choices if p != previous.patterns[:3] and p[0] != previous.patterns[-1]]
                first = self.rng.choice(choices)
                second = self.rng.choice([order for order in permutations(('electric', 'charge', 'grid'))
                                          if order[0] != first[-1] and order != first])
                patterns = first + second
        else:
            patterns = ({'ancient_catfish':'rain','coral_guardian':'grid','moonlight_jellyfish':'pulse','thunder_eel':'electric','phantom_shark':'charge'}[i],)
        centers = []
        for _ in range(ATTACK_BEATS):
            choices = [(x, y) for x in (109, 218, 327) for y in (36, 54, 72)
                       if not centers or (x, y) != centers[-1]]
            centers.append(self.rng.choice(choices))
        lanes = [min(2, int(self.y / 36))]
        for _ in range(ATTACK_BEATS-1):
            lanes.append(self.rng.choice([lane for lane in range(3) if lane != lanes[-1]]))
        # Telegraphs vary in length but always leave enough time to reach an
        # adjacent safe cell. Later rounds increase pressure within that floor.
        pressure = min(.16, .02 * max(0, self.boss.get('reeling_difficulty', 5) - 5)
                       + .02 * self.round + (.04 if self.phase == 2 else 0))
        beats = tuple(max(1.24, self.rng.uniform(1.4, 1.85) - pressure) for _ in range(ATTACK_BEATS))
        drops = []
        aim_offsets = []
        start = 0.0
        difficulty = self.boss.get('reeling_difficulty', 5)
        count = 30 + min(6, max(0, difficulty - 5) * 2)
        aimed_every = 6 if difficulty <= 6 else 5
        for index in range(count):
            offset = self.rng.uniform(-16, 16)
            x = (max(8, min(WIDTH-8, self.x + offset))
                 if index % aimed_every == 0 else self.rng.randint(8, WIDTH-8))
            if index % aimed_every == 0:
                aim_offsets.append((index, offset))
            start = index * (sum(beats)-.65) / (count-1)
            if index:
                start += self.rng.uniform(-.03, .03)
            drops.append((start, round(x)))
        self._plan = AttackPlan(
            tuple(drops),
            tuple(safe), tuple(centers), varied_choices(self.rng, ('stop', 'move'), ATTACK_BEATS),
            tuple(lanes), patterns, beats,
            tuple(self.rng.uniform(90, 135) for _ in range(ATTACK_BEATS)), self.rng.uniform(110, 140), tuple(aim_offsets))
        self._plan_key = key
        return self._plan

    def pattern_at(self, t):
        patterns = self.attack_plan.patterns
        beat, _ = self.attack_plan.beat_at(t)
        return patterns[min(len(patterns) - 1, beat)]

    @property
    def pattern(self):
        return self.pattern_at(self.elapsed)

    def hazards(self, t=None):
        t = self.elapsed if t is None else t
        return geometry(self.pattern_at(t), t, self.round, self.phase, self.attack_plan)

    def is_dangerous(self, t, x, y, moving):
        return danger(self.pattern_at(t), t, self.round, x, y, moving, self.phase, self.attack_plan)

    @property
    def duration(self): return sum(self.attack_plan.beat_lengths)


    def damage(self):
        if self.invulnerable>0 or self.state not in ('attack','reel'): return
        self.line=max(0,self.line-self.boss['base_damage']*(1-min(90,max(0,self.rod['resilience_pct']))/100))
        self.invulnerable=.65
        if self.line<=0:
            self.state='escaped'

    def tick(self,dt,mx=0,my=0,held=False):
        if self.state not in ('attack','reel'): return
        self.invulnerable=max(0,self.invulnerable-dt)
        previous_elapsed = self.elapsed
        self.elapsed+=dt
        if self.state=='attack':
            previous = (self.x, self.y)
            mag=max(1,math.hypot(mx,my)); self.x=min(WIDTH-7,max(7,self.x+mx/mag*105*dt)); self.y=min(HEIGHT-8,max(8,self.y+my/mag*105*dt))
            if self.elapsed>=self.duration:
                self.elapsed=0; self.state='reel'
                difficulty=self.boss.get('reeling_difficulty',5)+(1 if self.phase==2 else 0)
                self.reeling=Reeling(self.rod,{'rarity':'legendary','difficulty':difficulty,
                    'progress_speed_penalty_pct':self.boss.get('progress_speed_penalty_pct',0),
                    'resilience_pct':self.boss['resilience_pct'],
                    'movement_pattern':'dart' if self.phase==2 else self.boss.get('reeling_pattern','zigzag'),
                    'boss_encounter': True},
                    progress=20,rng=random.Random(self.rng.getrandbits(64)))
                return
            if self.pattern == 'rain':
                # Lock an aimed shot when it spawns. Falling shots never home
                # or change their telegraphed path, and no new RNG is sampled.
                plan = self.attack_plan
                drops = list(plan.drops)
                changed = False
                for index, offset in plan.aim_offsets:
                    start, _ = drops[index]
                    if previous_elapsed <= start < self.elapsed:
                        drops[index] = (start, max(8, min(WIDTH-8, self.x + offset)))
                        changed = True
                if changed:
                    self._plan = replace(plan, drops=tuple(drops))
            # A shuffled phase-two grid may begin after movement-heavy attacks.
            # Anchor its first warning to the hook's current cell, not a remote
            # tile chosen before the preceding attack.
            entry = self.round, self.phase, self.attack_plan.beat_at(self.elapsed)[0]
            if self.phase == 2 and self.pattern == 'grid' and self._grid_entry != entry:
                cells = list(self.attack_plan.safe_cells)
                cells[entry[2]] = nearest_cell(self.x, self.y)
                self._plan = replace(self.attack_plan, safe_cells=tuple(cells))
                self._grid_entry = entry
            if self.is_dangerous(self.elapsed,self.x,self.y,(self.x,self.y)!=previous): self.damage()

        elif self.state=='reel':
            result=self.reeling.tick(dt,held)
            if result=='caught':
                self.resistance=max(0,self.resistance-self.boss.get('resistance_max',100)*self.boss.get('resistance_per_successful_reel_pct',25)/100)
                self.round+=1; self.elapsed=0; self.reeling=None
                self.state='captured' if self.resistance==0 else 'attack'
                if self.state == 'attack': self.attack_plan
            elif result=='escaped':
                self.damage()
                self.reeling=None
                if self.state=='reel':
                    self.round+=1; self.elapsed=0; self.state='attack'
                    self.attack_plan

def geometry(pattern,t,round,phase=1,plan=None):
    """Returns hazard primitives: kind, coordinates; warning has no collision."""
    if pattern=='rain':
        out=[]
        drops = plan.drops if plan else tuple((i*.24, 18+(i*83+round*37)%400) for i in range(16))
        for start, x in drops:
            age=t-start
            if 0<=age<=1.5: out.append(('drop',(x,age*(plan.rain_speed if plan else 100)-10)))
        return out
    beat,q=plan.beat_at(t) if plan else (int(t/1.6),t%1.6)
    warning=q<.85
    if pattern=='grid':
        # Adjacent cells form a closed path. The old stride could require crossing
        # the entire arena during a 0.85s warning, which was impossible at 105px/s.
        safe=plan.safe_cells[min(len(plan.safe_cells)-1, beat)] if plan else (5,9,8,4,0,1,2,3,7,11,10,6)[(beat+round*3)%12]
        return [('safe' if i==safe else ('warn_rect' if warning else 'spike_rect'),(i%4*109,i//4*36,109,36)) for i in range(12)]
    if pattern=='pulse':
        cx,cy=plan.pulse_centers[min(len(plan.pulse_centers)-1, beat)] if plan else (109+(beat%2)*218,54)
        radius=8+max(0,q-.55)*(plan.pulse_speeds[min(len(plan.pulse_speeds)-1,beat)] if plan else 100)
        return [('pulse_warn' if q<.55 else 'ring',(cx,cy,radius))]
    if pattern=='electric':
        rule=plan.electric_rules[min(len(plan.electric_rules)-1, beat)] if plan else ('stop' if (beat+round)%2==0 else 'move')
        return [('warn_'+rule if warning else rule,())]
    if pattern=='charge':
        lane=plan.charge_lanes[min(len(plan.charge_lanes)-1, beat)] if plan else (beat+round)%3
        return [('warn_rect' if warning else 'charge_rect',(0,lane*36,WIDTH,36))]
    if pattern=='wave':
        return [('wave',(WIDTH-(t*130+i*145)%520,(i*36+round*36)%108)) for i in range(4)]
    if pattern=='orb':
        return [('orb',((i*97+t*85)%WIDTH,54+math.sin(t*2+i*1.3)*42)) for i in range(5 if phase==1 else 7)]
    return []

def danger(pattern,t,round,x,y,moving,phase=1,plan=None):
    for kind,p in geometry(pattern,t,round,phase,plan):
        if kind in ('spike_rect','charge_rect') and p[0]<=x<p[0]+p[2] and p[1]<=y<p[1]+p[3]: return True
        if kind=='stop' and moving or kind=='move' and not moving: return True
        if kind=='ring' and abs(math.hypot(x-p[0],y-p[1])-p[2])<8:return True
        if kind in ('drop','orb','wave') and math.hypot(x-p[0],y-p[1])<(14 if kind=='wave' else 10): return True
    return False
