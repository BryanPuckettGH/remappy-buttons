"""The test of this very handheld, button by button.

First the owner presses each back button when asked for it. Usually it arrives under its own name.
Where it does not, that is remembered, so that every job goes to the button the owner meant. Then all of them get
the same job for a moment: does it arrive at the gamepad that games see? Last the handheld shakes.
No driver can tell whether somebody feels that, so the panel asks. All of it ends by itself when the
panel stops asking, so nothing stays the way it was tried.

Where there are two known ways to do something, the second one is tried when the first did
not work. What was found out is remembered, for this handheld only.
"""

import time

from .gamepad import Gamepad

PARTS = ("buttons", "shake", "levels")
NAMES = "names"            # instead of a way to give jobs: no job at all, so that each button arrives as itself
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
    if isinstance(raw.get("gone"), list):          # buttons that the owner says are not there
        out["gone"] = [b for b in raw["gone"] if isinstance(b, str)]
    if isinstance(raw.get("names"), dict):
        out["names"] = {str(b): name if isinstance(name, str) else None for b, name in raw["names"].items()}
    return out


def learned(names, known):
    """What differs: {"Y3": "M3"} when the one marked Y3 arrives as M3. Nothing if that cannot be: every
    button has to be one of the known ones, and no two of them the same."""
    heard = {b: name for b, name in names.items() if name is not None}
    if not set(heard) | set(heard.values()) <= set(known) or len(set(heard.values())) < len(heard):
        return {}
    out = {b: name for b, name in heard.items() if name != b}
    free = [name for name in known if name not in heard.values()]
    rest = [b for b in known if b not in heard]                    # they were not pressed, or did nothing
    out.update(zip([b for b in rest if b not in free], [name for name in free if name not in rest]))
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
