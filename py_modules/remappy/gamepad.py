"""Button presses as games see them.

SteamOS reads the real buttons and passes them on as a gamepad of its own. That one
can be listened to: as a pretend Steam Deck controller, or as a pretend Xbox gamepad. Both
are only read, never held on to, so games and Steam notice nothing.
"""

import os
import struct
import time

from .pad import tilt

EVENT = struct.Struct("llHHi")             # struct input_event on 64-bit Linux
KEY, ABS = 1, 3
SOUTH = 0x130
KEYS = {0x130: "a", 0x131: "b", 0x133: "x", 0x134: "y", 0x136: "lb", 0x137: "rb", 0x138: "lt", 0x139: "rt",
        0x13A: "view", 0x13B: "menu", 0x13D: "l3", 0x13E: "r3", 0x220: "up", 0x221: "down", 0x222: "left", 0x223: "right"}
ARROWS = {16: ("left", "right"), 17: ("up", "down")}
# The Steam Deck's report, as in the Linux driver hid-steam: byte, then its bits from 0 to 7.
DECK = {8: ("rt", "lt", "rb", "lb", "y", "b", "x", "a"), 9: ("up", "right", "left", "down", "view", "steam", "menu", "L5"),
        10: ("R5",) + (None,) * 5 + ("l3", None), 11: (None, None, "r3"), 13: (None, "L4", "R4"), 14: (None, None, "quick")}
# A back button without a job arrives there under the name it has on a Steam Deck.
PADDLES = {"LeftPaddle1": "L4", "LeftPaddle2": "L5", "RightPaddle1": "R4", "RightPaddle2": "R5"}
STICKS = {0: 0, 1: 1, 3: 2, 4: 3}         # as in pad.py: left across and down, right across and down
LOOK_AGAIN_S = 5


def deck_pads(s):
    out = []
    for raw in s.glob("/sys/class/hidraw/hidraw*"):
        if "000028DE:00001205" not in (s.read(f"{raw}/device/uevent") or "").upper():
            continue
        number = s.read(f"{s.real(f'{raw}/device').rsplit('/', 1)[0]}/bInterfaceNumber")
        if number in (None, "02"):
            out.append(("deck", "/dev/" + raw.rsplit("/", 1)[1]))
    return out


def xbox_pads(s):
    """Only gamepads made by a program on this device, so nobody else's controller counts."""
    out = []
    for e in s.glob("/sys/class/input/event*"):
        words = (s.read(f"{e}/device/capabilities/key") or "").split()
        if len(words) < 5 or not int(words[-5], 16) >> (SOUTH - 256) & 1:
            continue
        if "/devices/virtual/input/" in s.real(e) + "/" and (s.read(f"{e}/device/id/vendor") or "").lower() != "28de":
            out.append(("xbox", "/dev/input/" + e.rsplit("/", 1)[1]))
    return out


class Gamepad:
    """`held`: what is pressed now, like pad.Pad. `pressed`: everything that was, also for a very short time."""

    def __init__(self, s, log=None):
        self.s, self.log = s, log or (lambda msg: None)
        self.open = {}                     # node: (kind, file number)
        self.held = set()
        self.pressed = set()
        self.sticks = (0, 0, 0, 0)
        self.look_at = 0.0

    def close(self):
        for _, fd in self.open.values():
            os.close(fd)
        self.open, self.held, self.sticks = {}, set(), (0, 0, 0, 0)

    def _look(self, now):
        if now < self.look_at:
            return
        self.look_at = now + LOOK_AGAIN_S
        for kind, node in deck_pads(self.s) + xbox_pads(self.s):
            if node not in self.open:
                try:
                    self.open[node] = kind, os.open(self.s.root + node, os.O_RDONLY | os.O_NONBLOCK)
                except OSError as e:
                    self.log(f"gamepad: {e}")

    def poll(self, now=None):
        self._look(time.monotonic() if now is None else now)
        for node, (kind, fd) in list(self.open.items()):
            try:
                for _ in range(64):
                    data = os.read(fd, 64 if kind == "deck" else EVENT.size * 32)
                    if not data:
                        break
                    if kind == "deck":
                        self._deck(data)
                    else:
                        self._xbox(data)
            except BlockingIOError:
                pass
            except OSError:                # it went away
                os.close(fd)
                del self.open[node]
                self.look_at = 0

    def _press(self, held):
        self.held = held
        self.pressed |= held

    def _deck(self, r):
        if len(r) < 56 or r[0] != 1 or r[2] != 9:
            return
        self._press({n for byte, names in DECK.items() for bit, n in enumerate(names) if n and r[byte] >> bit & 1})
        lx, ly, rx, ry = struct.unpack_from("<4h", r, 48)                  # up counts as more there
        self.sticks = tuple(tilt(v / 32767) for v in (lx, -ly, rx, -ry))

    def _xbox(self, data):
        for at in range(0, len(data) - EVENT.size + 1, EVENT.size):
            _, _, kind, code, value = EVENT.unpack_from(data, at)
            if kind == KEY and code in KEYS:
                self._press(self.held | {KEYS[code]} if value else self.held - {KEYS[code]})
            elif kind == ABS and code in STICKS:
                now = list(self.sticks)
                now[STICKS[code]] = tilt(value / 32767)
                self.sticks = tuple(now)
            elif kind == ABS and code in ARROWS:
                one, other = ARROWS[code]
                held = self.held - {one, other}
                self._press(held | {one if value < 0 else other} if value else held)
