"""Explicit state stack: only the top state receives input and advances time."""
from __future__ import annotations


class State:
    transparent = False

    def __init__(self, app):
        self.app = app

    def enter(self):
        pass

    def exit(self):
        pass

    def resume(self):
        pass

    def suspend(self):
        """Called before another state takes over input and updates."""
        pass

    def prepare_save(self):
        """Commit any pending award before leaving the adventure."""
        return True

    def handle_event(self, event):
        pass

    def update(self, dt):
        pass

    def draw(self, surface):
        raise NotImplementedError


class StateManager:
    def __init__(self):
        self.stack = []

    @property
    def current(self):
        return self.stack[-1] if self.stack else None

    def push(self, state):
        if self.current:
            self.current.suspend()
        self.stack.append(state)
        state.enter()

    def pop(self):
        if self.stack:
            self.stack.pop().exit()
        if self.current:
            self.current.resume()

    def replace(self, state):
        if self.stack:
            self.stack.pop().exit()
        self.push(state)

    def reset(self, state):
        while self.stack:
            self.stack.pop().exit()
        self.push(state)

    def handle_event(self, event):
        if self.current:
            self.current.handle_event(event)

    def update(self, dt):
        if self.current:
            self.current.update(dt)

    def draw(self, surface):
        if not self.stack:
            return
        start = len(self.stack) - 1
        while start > 0 and self.stack[start].transparent:
            start -= 1
        # Snapshot so accidental state mutations during draw cannot corrupt iteration.
        for state in tuple(self.stack[start:]):
            state.draw(surface)
