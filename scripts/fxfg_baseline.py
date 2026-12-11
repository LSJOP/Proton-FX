"""Fail-closed acceptance gate. Aggregate host counters are never a game baseline."""
import math

class BaselineGate:
    def __init__(self, seconds=10):
        self.seconds = seconds
        self.start = None
        self.stream = None
        self.last = None

    def observe(self, *, now, stream, game_bound, visible, foreground,
                requested, render_fps, presented_fps):
        valid = (game_bound and visible and foreground and not requested and stream is not None
                 and all(isinstance(x, (int, float)) and not isinstance(x, bool)
                         and math.isfinite(x) and x >= 20 for x in (render_fps, presented_fps)))
        if not valid or (self.last is not None and (now <= self.last or now-self.last > 2)) or stream != self.stream:
            self.start = None
        self.last, self.stream = now, stream
        if not valid:
            return False
        if self.start is None:
            self.start = now
        return now-self.start >= self.seconds
