"""Pilot real casts until a legendary bite is hooked; never grant encounters."""
import random
from unittest.mock import patch
import pygame

from fih.bosses.encounter import Encounter
from fih.screens.fishing import FishingState
from fih.screens.boss import BossState
from tests.helpers.fishing_pilot import shake_input, hold_rod


def fish_for_boss(app, boss_id, keys, seed=31, capture=None):
    boss = app.data.fish[boss_id]
    ordinary_catches = 0
    for cast in range(100):
        keys.clear()
        shore = app.states.current
        if boss['time'] != 'any' and shore.time.period != boss['time']:
            app.handle_events([pygame.event.Event(pygame.KEYDOWN, key=pygame.K_t)])
        hold_rod(app)
        app.handle_events([pygame.event.Event(pygame.KEYDOWN, key=pygame.K_f)])
        fishing = app.states.current
        assert isinstance(fishing, FishingState)
        fishing.session.rng.seed(seed + cast)
        if capture and cast == 0:
            capture('boss-casting')
        for step in range(12000):
            keys.clear()
            shake_input(app)
            if fishing.session.state == 'bite':
                legendary = fishing.session.species['id'] == boss_id
                if legendary and capture:
                    capture('legendary-bite')
                # Seed the real encounter at construction for reproducible QA;
                # production encounters keep their independent random generator.
                event = pygame.event.Event(pygame.KEYDOWN, key=pygame.K_SPACE)
                if legendary:
                    with patch('fih.screens.boss.Encounter', side_effect=lambda boss, **kwargs:
                               Encounter(boss, rng=random.Random(seed + cast), **kwargs)):
                        app.handle_events([event])
                else:
                    app.handle_events([event])
                if legendary:
                    battle = app.states.current
                    assert isinstance(battle, BossState) and battle.boss_id == boss_id
                    return battle, cast + 1, ordinary_catches
            if fishing.session.state == 'reeling':
                reel = fishing.session.reel
                keys[pygame.K_SPACE] = reel.bar_y + reel.velocity * .2 > reel.fish_y
            app.states.update(1 / 120)
            if step % 600 == 0:
                pygame.event.pump()
            if fishing.session.state in ('caught', 'escaped'):
                ordinary_catches += fishing.session.state == 'caught'
                if fishing.session.state=='escaped':
                    app.states.update(.61) # non-modal snap recovery returns automatically
                else:
                    app.handle_events([pygame.event.Event(pygame.KEYDOWN, key=pygame.K_RETURN)])
                break
        else:
            raise AssertionError('Fishing did not resolve')
    raise AssertionError(f'No legendary bite in 100 casts: {boss_id}')
