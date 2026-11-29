"""Timed Q/W/E/R beats, with a separate RNG from fish selection."""
import random


class ShakeSequence:
    KEYS = ('q', 'w', 'e', 'r')
    PROMPT_INTERVAL = .8
    TARGET_TIME = .55
    PERFECT_WINDOW = .085
    GOOD_WINDOW = .20
    TARGET_RANGE = (.42, .72)

    def __init__(self, required, rng=None):
        self.required = required
        self.rng = rng or random.Random()
        self.hits = 0.0
        self.letter = self.rng.choice(self.KEYS)
        self.randomize_timing()
        self.elapsed = 0.0
        self.attempted = False
        self.feedback_remaining = 0.0
        self.rating = ''

    def randomize_timing(self):
        # Keep the full Perfect/Good windows, with time for feedback after a tap.
        self.TARGET_TIME = self.rng.uniform(*self.TARGET_RANGE)
        self.PROMPT_INTERVAL = self.TARGET_TIME + .25

    @property
    def complete(self):
        return self.hits >= self.required

    @property
    def can_press(self):
        return not self.complete and not self.attempted

    @property
    def cooldown(self):
        return max(0.0, self.PROMPT_INTERVAL - self.elapsed) if self.attempted else 0.0

    @property
    def in_perfect_window(self):
        return abs(self.elapsed - self.TARGET_TIME) <= self.PERFECT_WINDOW

    def press(self, key):
        if not self.can_press:
            return False
        self.attempted = True
        if key.lower() != self.letter:
            self.rating = 'Wrong key'
            self.feedback_remaining = self.PROMPT_INTERVAL - self.elapsed
            return False
        error = abs(self.elapsed - self.TARGET_TIME)
        if error <= self.PERFECT_WINDOW:
            self.rating, credit = 'Perfect!', 2.0
        elif error <= self.GOOD_WINDOW:
            self.rating, credit = 'Good', 1.0
        else:
            self.rating, credit = ('Early' if self.elapsed < self.TARGET_TIME else 'Late'), .5
        self.hits = min(self.required, self.hits + credit)
        self.feedback_remaining = max(.12, self.PROMPT_INTERVAL - self.elapsed)
        return True

    def tick(self, dt):
        if self.complete:
            return
        self.elapsed += max(0.0, dt)
        self.feedback_remaining = max(0.0, self.feedback_remaining - max(0.0, dt))
        if self.elapsed >= self.PROMPT_INTERVAL:
            # A stalled frame starts one fresh beat; idle never earns credit.
            self.elapsed = 0.0
            self.attempted = False
            self.feedback_remaining = 0.0
            self.rating = ''
            self.letter = self.rng.choice([key for key in self.KEYS if key != self.letter])
            self.randomize_timing()
