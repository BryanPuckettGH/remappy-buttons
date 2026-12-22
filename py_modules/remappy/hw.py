"""Finding and touching the hardware. Everything goes through `Sys`, so
the tests can swap in a pretend device.

`Sys` comes from Steamy Legion, Copyright (c) 2026 Bryan Puckett, BSD-3-Clause.
"""

import fcntl
import glob
import os
import subprocess
import time

VENDOR = "17ef"
# Controller firmware before 2025 calls itself 618x, newer firmware 61Ex. The last
# digit says how the controllers are used: Xbox mode, two kinds of DInput, FPS mode.
PRODUCTS = ("6182", "6183", "6184", "6185", "61eb", "61ec", "61ed", "61ee")
CONTROLLERS = (VENDOR, PRODUCTS)
CLEAN_ENV = {"PATH": "/usr/bin:/bin:/usr/sbin:/sbin"}   # Decky's own library path breaks system programs


class Sys:
    """Small file helpers with a swappable root. Only `write` says whether it worked."""

    def __init__(self, root="", log=None):
        self.root = root
        self.log = log or (lambda msg: None)

    def read(self, path):
        try:
            with open(self.root + path) as f:
                return f.read().strip()
        except (OSError, UnicodeDecodeError):
            return None

    def num(self, path, scale=1):
        try:
            return int(self.read(path)) / scale
        except (TypeError, ValueError):
            return None

    def write(self, path, value):
        """Once, and True if it was taken. A driver may answer that it took nothing at all,
        and Python's own files would then ask again for ever."""
        data = str(value).encode()
        try:
            fd = os.open(self.root + path, os.O_WRONLY | os.O_TRUNC)
            try:
                return os.write(fd, data) == len(data) or not data
            finally:
                os.close(fd)
        except OSError as e:
            self.log(f"write {path}={value} failed: {e}")
            return False

    def feature(self, node, data):
        """A message for the controller itself. `node` comes from find_hidraw."""
        try:
            fd = os.open(node, os.O_RDWR | os.O_NONBLOCK)
            try:
                fcntl.ioctl(fd, 3 << 30 | len(data) << 16 | ord("H") << 8 | 6, data)      # HIDIOCSFEATURE
            finally:
                os.close(fd)
            return True
        except OSError as e:
            self.log(f"message to {node} failed: {e}")
            return False

    def glob(self, pattern):
        return sorted(p[len(self.root):] for p in glob.glob(self.root + pattern))

    def real(self, path):
        return os.path.realpath(self.root + path)[len(os.path.realpath(self.root)) if self.root else 0:]


def slept():
    """Seconds this device has been asleep since it was started."""
    return time.clock_gettime(time.CLOCK_BOOTTIME) - time.clock_gettime(time.CLOCK_MONOTONIC)


def find_hidraw(s, usb=CONTROLLERS):
    """The controllers' configuration channel: it carries every button and takes the
    remapping commands. InputPlumber may have moved the node out of the way. On a ROG Ally
    it is the part that also has the vibration setting."""
    for raw in sorted(s.glob("/sys/class/hidraw/hidraw*"), key=lambda r: s.read(f"{r}/device/vibration_intensity") is None):
        info = (s.read(f"{raw}/device/uevent") or "").lower()
        if not any(f"0000{usb[0]}:0000{p}" in info for p in usb[1]):
            continue
        interface = s.real(f"{raw}/device").rsplit("/", 1)[0]
        if s.read(f"{raw}/device/vibration_intensity") is None and s.read(f"{interface}/bInterfaceNumber") != "02":
            continue
        name = raw.rsplit("/", 1)[1]
        for node in (f"/dev/{name}", f"/dev/inputplumber/sources/{name}"):
            if os.path.exists(s.root + node):
                return s.root + node
    return None


def find_usb(s, usb=CONTROLLERS):
    """(bus, device) numbers of the controllers."""
    for f in s.glob("/sys/bus/usb/devices/*/idVendor"):
        d = f.rsplit("/", 1)[0]
        if s.read(f) == usb[0] and s.read(f"{d}/idProduct") in usb[1]:
            bus, dev = s.num(f"{d}/busnum"), s.num(f"{d}/devnum")
            if bus and dev:
                return int(bus), int(dev)
    return None


def ask(*args, timeout=5):
    """What a system program says, or None if it is missing, fails or takes too long."""
    try:
        r = subprocess.run(args, capture_output=True, text=True, errors="replace", timeout=timeout, env=CLEAN_ENV)
        return r.stdout if r.returncode == 0 else None
    except (OSError, subprocess.TimeoutExpired):
        return None


def run(*args, timeout=5):
    try:
        return subprocess.run(args, capture_output=True, timeout=timeout, env=CLEAN_ENV).returncode == 0
    except (OSError, subprocess.TimeoutExpired):
        return False
