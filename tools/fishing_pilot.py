"""Verification input only: read and tap the visible shake letter like a player."""
import pygame


def shake_session_input(session):
    if session.state == 'shaking' and session.shake.can_press and session.shake.in_perfect_window:
        session.press_shake(session.shake.letter)


def shake_input(app):
    state = app.states.current
    session = getattr(state, 'session', None)
    if session is not None and session.state == 'shaking' and session.shake.can_press and session.shake.in_perfect_window:
        key = pygame.key.key_code(session.shake.letter)
        app.handle_events([pygame.event.Event(pygame.KEYDOWN, key=key),
                           pygame.event.Event(pygame.KEYUP, key=key)])


def hold_rod(app):
    shore = app.states.current
    if hasattr(shore, 'using_rod') and not shore.using_rod:
        app.handle_events([pygame.event.Event(pygame.KEYDOWN, key=pygame.K_1),
                           pygame.event.Event(pygame.KEYUP, key=pygame.K_1)])
