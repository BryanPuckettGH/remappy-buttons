"""The controllers' own settings, as far as the Linux drivers offer them: vibration,
touchpad, and when a detached controller turns itself off.

They stay in the controllers, so how they were is remembered before the first change.
"""

import time

from . import hw

YES_NO = {"true": "true", "false": "false"}
PERCENT = ("25", "50", "75", "100")
OTHER = "other"            # the controllers hold something that is not one of our choices


def same(*words):
    return {w: w for w in words}


# Which of the controllers' parts has the settings: a pattern, and a file only that part has.
PLACES = {
    "lenovo": ("*:17EF:61E*", "rumble_intensity"), "go_s": ("*:1A86:E31*", "touchpad/enabled"),
    "asus": ("*:0B05:*", "vibration_intensity"), "msi": ("*:0DB0:190*", "rumble_intensity_left"),
    "oxp": ("*:1A86:FE00*", "rumble_intensity"),
}
# kind: {name: (files, {our word: what the file says})}
CONTROLS = {
    "lenovo": {
        "rumble": (("rumble_intensity",), same("off", "low", "medium", "high")),
        "rumble_style": (("left_handle/rumble_mode", "right_handle/rumble_mode"), same("standard", "fps", "racing", "spg", "rpg")),
        "touchpad": (("touchpad/enabled",), YES_NO),
        "touchpad_rumble": (("touchpad/vibration_enabled",), YES_NO),
        "auto_off": (("left_handle/auto_sleep_time", "right_handle/auto_sleep_time"), same("0", "5", "10", "15", "30", "60")),
    },
    "go_s": {"touchpad": (("touchpad/enabled",), YES_NO)},
    "asus": {"strength": (("vibration_intensity",), {p: f"{p} {p}" for p in PERCENT})},
    "msi": {"strength": (("rumble_intensity_left", "rumble_intensity_right"), same(*PERCENT))},
    "oxp": {"strength": (("rumble_intensity",), dict(zip(PERCENT, "1345")))},
}
# An Xbox Ally X answers like this until somebody has set it. Writing it back would switch the vibration off.
NOT_SET_YET = {"0 0": "100 100"}
# The driver also says this when a controller did not answer. So it is never put back: for
# minutes until a controller turns off, 0 means never, and a forgotten one would run empty.
UNSURE = {"auto_off": "0"}
# This file repeats what the driver was told once. The controllers forget it in their sleep, and nobody tells them again
# (measured by the maker of Ally Fix, and to be read in hid-asus-ally.c).
FORGOTTEN = {"asus": {"strength"}}
# The driver waits 50 ms for an answer (GO_COMMAND_TIMEOUT_MS in hid-lenovo-go.c). After some settings, above all how
# the vibration feels, these controllers are busy for longer. The driver then says that it failed although it worked,
# and the next questions fail too. So what counts is what the controllers say once they answer again.
SLOW = ("lenovo",)
SETTLE_S, PAUSE_S = 1.5, 0.1


class Controls:
    def __init__(self, s, kind, usb=None):
        self.s, self.kind, self.usb, self.all = s, kind, usb, CONTROLS.get(kind, {})
        self.sent = {}             # file: (what it says, what the controllers were told past it)
        self.forgetful = FORGOTTEN.get(kind, set())
        self.doubt = set()         # settings to send even if the file already says so
        self.known = {}            # our word for each setting, as last read
        self.how = {}              # for the report: how the last change of each file went

    def _files(self, name):
        """The files of a setting, or an empty list if they are not there (yet)."""
        out = []
        for f in self.all[name][0]:
            pattern, only = PLACES[self.kind]
            found = [f"{p[:-len(only) - 1]}/{f}" for p in self.s.glob(f"/sys/bus/hid/devices/{pattern}/{only}")]
            out += found[:1]
        return out if len(out) == len(self.all[name][0]) else []

    def _ask(self, file):
        """The controllers can answer with their answer to the question before. Two equal ones are right."""
        a, b = self.s.read(file), self.s.read(file)
        said = a if a == b else self.s.read(file)
        behind, told = self.sent.get(file, (None, None))
        return told if behind is not None and behind == said else said

    def raw(self, name):
        """What the files say, to put it back one day. None if there is nothing to read."""
        said = [self._ask(f) for f in self._files(name)]
        return None if not said or None in said else "|".join(NOT_SET_YET.get(v, v) for v in said)

    def read(self):
        """Our word for each setting. One that was never read is left out. One that is there and only does not answer
        right now is still what it was."""
        out = {}
        for name, (_, words) in self.all.items():
            said = {self._patiently(f) for f in self._files(name)}
            if said and None not in said:
                out[name] = next((w for w, text in words.items() if said == {text}), OTHER)
            elif said and name in self.known:
                out[name] = self.known[name]
        self.known = dict(out)
        return out

    def _patiently(self, file):
        said = self._ask(file)
        if said is None and self.kind in SLOW:
            time.sleep(PAUSE_S)
            said = self._ask(file)
        return said

    def write(self, name, word):
        return word in self.all.get(name, ((), ()))[1] and self._write(name, [self.all[name][1][word]])

    def put_back(self, name, raw):
        return name in self.all and self._write(name, [None if v == UNSURE.get(name) else v for v in raw.split("|")])

    def _write(self, name, texts):
        """Only what differs: the controllers buzz each time their vibration is set. None: leave it."""
        files = self._files(name)
        texts = texts if len(texts) == len(files) else texts[:1] * len(files)
        sure = name not in self.doubt
        ok = bool(files) and all([t is None or sure and self._ask(f) == t or self._tell(f, t) for f, t in zip(files, texts)])
        if ok:
            self.doubt.discard(name)
        return ok

    def _tell(self, file, text):
        self.sent.pop(file, None)
        if self.kind in SLOW:
            return self._tell_slowly(file, text)
        return self.s.write(file, text) or self.kind == "asus" and file.endswith("vibration_intensity") and self._past(file, text)

    def _tell_slowly(self, file, text):
        start, taken, said = time.monotonic(), [], None
        for _ in range(2):
            taken.append(self.s.write(file, text))
            end = time.monotonic() + SETTLE_S
            while said != text and time.monotonic() < end:
                said = self._ask(file)
                if said != text:
                    time.sleep(PAUSE_S)
            if said == text:
                break
        self.how[file.split("/devices/", 1)[-1].split("/", 1)[-1]] = {
            "asked": text, "driver said yes": taken, "controllers say": said, "ms": round((time.monotonic() - start) * 1000)}
        return said == text

    def _past(self, file, text):
        """Until SteamOS 3.9.8 the driver refused more than 64 of 100. The controllers take it
        with the same message that the driver sends (seen on an Ally X, see README)."""
        node = hw.find_hidraw(self.s, self.usb)
        if not node or not self.s.write(file, "64 64"):
            return False
        ok = self.s.feature(node, bytes([0x5A, 0xD1, 0x06, 0x02, *map(int, text.split())]).ljust(64, b"\0"))
        if ok:
            self.sent[file] = self.s.read(file), text
        return ok

    def forget(self):
        """After a start, sleep or a reconnect nobody knows what the controllers were told past the file."""
        self.sent.clear()
        self.doubt = set(self.forgetful)
