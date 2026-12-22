"""The short check: what works on this very handheld?

No driver can tell whether a job arrives in a game, or whether the handheld really shakes. So
this part listens for a back button while the owner presses it, lets the handheld shake once, and
the panel asks what they felt. All of it ends by itself when the panel stops asking, so nothing
stays the way it was tried.

Where there are two known ways to do something, the second one is tried when the first did
not work. What worked is remembered, for this handheld only.
"""

import time

from .gamepad import Gamepad

PARTS = ("buttons", "shake")
JOB = "l3"                 # for the time of the check: clicking a stick does nothing in Steam's menus
ASKING_S = 5               # the panel asks far more often than that
LISTEN_S = 0.05


def clean(raw):
    """What was remembered: {"on": the handheld, "buttons": {"ok": True, "way": "plumber"}, ...}"""
    if not isinstance(raw, dict) or not isinstance(raw.get("on"), str):
        return {}
    out = {"on": raw["on"]}
    for part in PARTS:
        got = raw.get(part)
        if isinstance(got, dict) and isinstance(got.get("ok"), bool):
            out[part] = {"ok": got["ok"], "way": got["way"] if isinstance(got.get("way"), str) else None}
    return out


class Listening:
    """Does the job of a back button arrive at the gamepad that games see?"""

    def __init__(self, s, clock=None):
        self.pad, self.clock = Gamepad(s), clock or time.monotonic
        self.came, self.asked_at = False, self.clock()

    def asked(self):
        self.asked_at = self.clock()
        return self.came

    def look(self):
        """False when nobody asks any more."""
        self.pad.poll()
        self.came = JOB in self.pad.pressed
        return self.clock() - self.asked_at < ASKING_S

    def close(self):
        self.pad.close()
