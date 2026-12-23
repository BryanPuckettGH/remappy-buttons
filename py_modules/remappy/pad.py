"""The controllers of the original Legion Go: reading which buttons are pressed, and
giving the back buttons other jobs.

The remapping commands come from LegionGoRemapper, Copyright (c) 2023 Aarron Lee,
BSD-3-Clause. Button positions in the report: Handheld Daemon and InputPlumber docs.
"""

import os
import threading
import time

from . import hw

SIDES = {"left": 0x03, "right": 0x04}

# Back buttons: (controller, code). M1 is RB, see gear.py.
BACK = {"Y1": ("left", 0x1C), "Y2": ("left", 0x1D), "Y3": ("right", 0x1E), "M2": ("right", 0x21), "M3": ("right", 0x22)}
JOBS = {
    "a": 0x12, "b": 0x13, "x": 0x14, "y": 0x15, "lb": 0x16, "lt": 0x17, "rb": 0x18, "rt": 0x19,
    "l3": 0x03, "ls_up": 0x04, "ls_down": 0x05, "ls_left": 0x06, "ls_right": 0x07,
    "r3": 0x08, "rs_up": 0x09, "rs_down": 0x0A, "rs_left": 0x0B, "rs_right": 0x0C,
    "up": 0x0D, "down": 0x0E, "left": 0x0F, "right": 0x10, "view": 0x23, "menu": 0x24,
}
NORMAL = 0x00

# Each byte from its highest bit to its lowest, as InputPlumber's own list has them. Confirmed by the owner of a
# real Legion Go: read the other way round, Y3 was M3, M2 was M1, and Y1 and Y2 were Menu and View.
BITS = {18: ("legion_l", "legion_r", "l3", "r3", "up", "down", "left", "right"),
        19: ("a", "b", "x", "y", "lb", "lt", "rb", "rt"),
        20: ("Y1", "Y2", "Y3", "M1", "M2", "M3", "view", "menu"),
        21: ("wheel",)}
STICKS = 14           # four bytes: left stick across and down, right stick across and down. 128 is the middle
WHEEL = 25            # the byte that changes while the wheel is turned
REPORT, LAYOUT = 0x04, 0x74


def packet(*data):
    return bytes(data) + bytes([0xCD] * (64 - len(data)))


def tilt(v):
    """How far a stick is moved, from -4 to 4. -1 to 1 comes in, and a stick at rest is never quite at 0."""
    return 0 if abs(v) < 0.2 else max(-4, min(4, round(v * 4)))


def job_command(button, job):
    side, code = BACK[button]
    return packet(0x05, 0x07, 0x6C, 0x02, SIDES[side], code, JOBS.get(job, NORMAL), 0x01)


def pressed(report):
    return {name for byte, names in BITS.items() for bit, name in enumerate(names) if report[byte] >> (7 - bit) & 1}


class Pad:
    """Used twice: one to listen while the panel is open, one to send."""

    def __init__(self, s, log=None):
        self.s, self.log = s, log or (lambda msg: None)
        self.fd = self.node = None
        self.held = set()          # pressed now
        self.pressed = set()       # everything that was, also for a very short time
        self.sticks = (0, 0, 0, 0)
        self.rb = set()            # all that ever came along with RB, for the report: does M1 differ in anything?
        self.wheel = None
        self.retry_at = 0.0
        self.lock = threading.Lock()

    def _open(self, now):
        if self.fd is not None:
            return True
        if now < self.retry_at:
            return False
        self.retry_at = now + 3
        self.node = hw.find_hidraw(self.s)
        if self.node:
            try:
                self.fd = os.open(self.node, os.O_RDWR | os.O_NONBLOCK)
                return True
            except OSError as e:
                self.log(f"controllers: {e}")
        return False

    def close(self):
        if self.fd is not None:
            os.close(self.fd)
        self.fd = None
        self.held, self.sticks = set(), (0, 0, 0, 0)

    def send(self, command):
        with self.lock:
            return self._send(command)

    def _send(self, command):
        now = time.monotonic()
        for _ in range(2):
            if not self._open(now):
                return False
            try:
                return os.write(self.fd, command) == len(command)
            except OSError as e:
                self.log(f"controllers: {e}")
                self.close()
                self.retry_at = 0
        return False

    def poll(self):
        """Reads what happened since the last look."""
        if not self._open(time.monotonic()):
            return
        for _ in range(64):
            try:
                r = os.read(self.fd, 64)
            except BlockingIOError:
                return
            except OSError:
                self.close()
                return
            if not r:
                return
            if len(r) > WHEEL and r[0] == REPORT and r[2] == LAYOUT:
                self.held = pressed(r)
                self.sticks = tuple(tilt((v - 128) / 127) for v in r[STICKS:STICKS + 4])
                if "rb" in self.held and len(self.rb) < 12:
                    self.rb.add((r[9:14] + r[18:22] + r[24:25]).hex())
                self.pressed |= self.held | ({"wheel"} if self.wheel not in (None, r[WHEEL]) else set())
                self.wheel = r[WHEEL]
