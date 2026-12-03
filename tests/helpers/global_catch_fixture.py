"""Explicitly chosen optional-roll fixtures for QA, never production RNG changes."""
import random
from fih.fishing.rules import boss_bite_chance


class FixedOptionalRoll(random.Random):
    def __init__(self,value):
        super().__init__(733)
        self.value=value

    def random(self):return self.value


def prepare_optional_roll(session,fish_id,period):
    active_time='night' if session.progress.current_region=='final_boss' else period
    boss_probability=(boss_bite_chance(session.boss,session.rod,session.bait,
        time=active_time,season=session.clock.season,weather=session.clock.weather)
        if session.rules.boss_ready(session.boss['id'],session.spot_id,period) else 0)
    boundary=min(boss_probability,1-session.optional_probability)
    for fish,chance in session.optional_distribution:
        if fish['id']==fish_id:
            session.rng=FixedOptionalRoll(boundary+chance/2)
            session.state='shaking';session.shake.hits=session.shake.required
            return
        boundary+=chance
    raise AssertionError('Optional catch not eligible: '+fish_id)
