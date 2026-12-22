"""Back buttons through InputPlumber.

InputPlumber is the part of SteamOS that turns the controllers into the gamepad that games
see. Each handheld has a profile there, a list of "this button does that". A back button gets
its job by a line of ours in that list. All other lines stay as they are, word for word, and
nothing is written to a file: after a restart InputPlumber has its own list again.

This is also the only way on a newer SteamOS (InputPlumber 0.72 and later): a job stored in
the controllers themselves never arrives, because InputPlumber reads which button was really
pressed. That a real controller takes such a list was shown by the maker of Legion Go 2
Companion, for two other buttons of the Legion Go 2.
"""

import json
import re
import time

from . import hw
from .reconnect import BUS, HOLDS, NAME

FACE = "org.shadowblip.Input.CompositeDevice"
# A gamepad that is plugged in can be in InputPlumber's hands too. Its buttons are not ours.
HANDHELD = re.compile(r"legion go|\brog\b|msi claw|onexplayer|aokzoe|ayaneo|konkr|zotac|\bgpd\b|\bayn\b", re.I)
SHAKES = "org.shadowblip.Output.ForceFeedback"
STRENGTH = "0.8"
SHAKE_S = ((0.25, 0.15), (0.25, 0.15), (0.6, 0))        # on and off: two short ones and a long one, so that it can be compared
WAIT_S = 2             # Decky allows five seconds for giving everything back

# How InputPlumber calls the buttons. Its x is North and its y is West, whatever they look like.
BUTTONS = {
    "a": "South", "b": "East", "x": "North", "y": "West", "view": "Select", "menu": "Start",
    "lb": "LeftBumper", "rb": "RightBumper", "l3": "LeftStick", "r3": "RightStick",
    "up": "DPadUp", "down": "DPadDown", "left": "DPadLeft", "right": "DPadRight",
    "steam": "Guide", "quick": "QuickAccess", "picture": "Screenshot",
}
TRIGGERS = {"lt": "LeftTrigger", "rt": "RightTrigger"}
STICKS = {"ls": "LeftStick", "rs": "RightStick"}
NOTHING = "nothing"
MORE = ("steam", "quick", "picture", NOTHING)       # jobs that the controllers cannot store by themselves

OURS = re.compile(r"- name: Remappy (\w+) (\w+)\n")
# Glowy looked after the back buttons before this app did, and takes its own lines out when it hands them over.
# One that is still there was left behind by a crash, and belongs to nobody any more.
LEFT_BEHIND = re.compile(r"- name: Glowy \w+ \w+\n")
SOURCE = re.compile(r"^  source_event:\n    gamepad:\n      button: (\w+)\n", re.M)


def block(button, source, job):
    """One line of the list, written the way InputPlumber writes it."""
    side, _, way = job.partition("_")
    if job == NOTHING:
        does = "  target_events: []\n"
    elif job in TRIGGERS:
        does = f"  target_events:\n  - gamepad:\n      trigger:\n        name: {TRIGGERS[job]}\n"
    elif side in STICKS and way:
        does = f"  target_events:\n  - gamepad:\n      axis:\n        name: {STICKS[side]}\n        direction: {way}\n"
    else:
        does = f"  target_events:\n  - gamepad:\n      button: {BUTTONS[job]}\n"
    return f"- name: Remappy {button} {job}\n  source_event:\n    gamepad:\n      button: {source}\n{does}"


def split(profile):
    """What comes before the list, and its entries. None if it does not look as expected."""
    head, mark, rest = profile.partition("\nmapping:")
    if not mark or not re.search(r"^kind: DeviceProfile$", head, re.M):
        return None
    if rest.strip() in ("", "[]"):
        return head, []
    if not rest.startswith("\n- name:"):
        return None
    rest = rest[1:] if rest.endswith("\n") else rest[1:] + "\n"
    entries = re.split(r"^(?=- )", rest, flags=re.M)[1:]
    return (head, entries) if all(SOURCE.search(e) or "source_event:" in e for e in entries) and not re.search(r"^[^\s-]", rest, re.M) else None


def join(head, entries):
    return head + ("\nmapping:\n" + "".join(entries) if entries else "\nmapping: []\n")


class Plumber:
    def __init__(self, buttons, running, log=None):
        """`buttons`: {"left": {"Y1": "LeftPaddle1"}, "right": ...}, with their names in
        InputPlumber. `running`: is InputPlumber in charge on this handheld?"""
        self.known, self.running, self.log = buttons or {}, running, log or (lambda msg: None)
        self.path = self.name = None
        self.offers = {}            # {"Y1": "LeftPaddle1"}, only what this device really reports
        self.names = {}             # {"Y3": "M3"}: on this handheld Y3 arrives under the name of M3, see check.py
        self.before = {}            # entries that somebody else had made, by the button in InputPlumber
        self.clean = False          # surely no line of ours in there

    def sides(self):
        return {side: [b for b in some if b in self.offers] for side, some in self.known.items()}

    def learn(self, names):
        if names != self.names:
            self.names, self.path, self.clean = dict(names), None, False

    def _get(self, path, *what):
        said = hw.ask(*BUS, "--json=short", "get-property", NAME, path, FACE, *what, timeout=WAIT_S)
        return [json.loads(line)["data"] for line in said.splitlines()] if said else None

    def look(self):
        """True: InputPlumber has the buttons. False: it is not used here, or knows nothing of
        them. None: it is, but the controllers are away or it does not answer."""
        self.path, met = None, False
        if not self.known or not self.running():
            return False
        try:
            tree = hw.ask(*BUS, "--list", "tree", NAME, timeout=WAIT_S) or ""
            for path in (m.group().strip() for m in HOLDS.finditer(tree)):
                got = self._get(path, "Name", "Capabilities")
                if not got or not HANDHELD.search(got[0]):
                    continue
                met = True
                known = {b: name for some in self.known.values() for b, name in some.items()}
                known = {b: known[self.names.get(b, b)] for b in known}
                offers = {b: name for b, name in known.items() if f"Gamepad:Button:{name}" in got[1]}
                if offers:
                    self.path, self.name, self.offers = path, got[0], offers
                    return True
        except (ValueError, KeyError, TypeError, IndexError) as e:
            self.log(f"InputPlumber: {e!r}")
        return False if met else None

    def _profile(self):
        said = self.path and hw.ask(*BUS, "--json=short", "call", NAME, self.path, FACE, "GetProfileYaml", timeout=WAIT_S)
        try:
            return json.loads(said)["data"][0] if said else None
        except (ValueError, KeyError, TypeError, IndexError):
            return None

    def give(self, jobs, clear=True):
        """The jobs of all back buttons, {} for none. False if that did not work. It is asked
        first what is there, so nothing is sent when nothing is to be changed. `clear`: also take
        out what Glowy left behind."""
        wanted = {b: j for b, j in jobs.items() if b in self.offers}
        if self.clean and not wanted:
            return True
        profile = self._profile()
        if profile is None and self.look():
            profile = self._profile()
        parts = split(profile) if profile else None
        if not parts:
            if profile:
                self.log("InputPlumber: a profile this app does not understand, so it is left alone")
            return False
        left = clear and any(LEFT_BEHIND.match(e) for e in parts[1])
        lines = {self.offers[b]: (b, j) for b, j in wanted.items()}
        self.clean = not wanted and not self.lines(parts[1]) and not left
        if self.lines(parts[1]) == lines and not left:
            return True
        new = join(parts[0], self._with([e for e in parts[1] if not (clear and LEFT_BEHIND.match(e))], wanted))
        if not hw.run(*BUS, "call", NAME, self.path, FACE, "LoadProfileFromYaml", "s", new, timeout=WAIT_S):
            return False
        for pause in (0, 0.2, 0.5):         # it says yes a moment before its list is the new one
            time.sleep(pause)
            now = split(self._profile() or "")
            if now and self.lines(now[1]) == lines:
                self.clean = not wanted
                return True
        return False

    def _with(self, entries, jobs):
        ours, had = {self.offers[b]: block(b, self.offers[b], jobs[b]) for b in self.offers if jobs.get(b)}, self.lines(entries)
        self.before = {source: e for source, e in self.before.items() if source in had}        # it was started again since
        out = []
        for e in entries:
            source = SOURCE.search(e)
            if OURS.match(e):
                continue
            if source and source[1] in ours:
                self.before.setdefault(source[1], []).append(e)
            else:
                out.append(e)
        for source in had:
            if source not in ours:
                out += self.before.pop(source, [])
        return out + list(ours.values())

    def shake(self):
        """The handheld shakes, by the same road that a game's vibration takes. False if it cannot be asked to."""
        def say(*what):
            return bool(self.path) and hw.run(*BUS, "call", NAME, self.path, SHAKES, *what, timeout=WAIT_S)
        if not self.path:
            self.look()
        try:
            for on, off in SHAKE_S:
                if not say("Rumble", "d", STRENGTH):
                    return False
                time.sleep(on)
                say("Stop")
                time.sleep(off)
            return True
        finally:
            say("Stop")

    @staticmethod
    def jobs(entries):
        return {m[1]: m[2] for m in map(OURS.match, entries) if m}

    @staticmethod
    def lines(entries):
        """Ours, by the button in InputPlumber that they are for."""
        return {SOURCE.search(e)[1]: OURS.match(e).groups() for e in entries if OURS.match(e) and SOURCE.search(e)}

    def describe(self):
        """For the report."""
        parts = split(self._profile() or "")
        shakes = self.path and hw.ask(*BUS, "get-property", NAME, self.path, SHAKES, "Enabled", timeout=WAIT_S)
        return {"back buttons through it": bool(self.path), "device": self.name, "buttons": self.offers,
                "jobs there": self.jobs(parts[1]) if parts else None, "vibration there": shakes and shakes.strip()}
