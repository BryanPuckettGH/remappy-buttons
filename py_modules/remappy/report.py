"""The plain-text report. It works on any handheld, also on one the app does not know,
because a report from its owner is how the app gets to know it.

It only reads, and only from this list of files. So a serial number, a name or an
address cannot slip in: they are simply not on the list. Nothing here can crash the
report either; a part that fails says so.
"""

import os
import re
import time

from . import hw

MOST = 300                 # characters of one value
LEDS = ("enabled", "mode", "profile", "effect", "effect_index", "speed", "speed_range", "multi_index", "multi_intensity",
        "multi_max_intensity", "brightness", "max_brightness", "sleep_animation")
HID_VALUES = ("firmware_version", "fw_version", "mcu_version", "os_mode", "mode", "gamepad_mode", "rumble_intensity", "vibration_intensity",
              "rumble_intensity_left", "rumble_intensity_right", "enabled", "touchpad/enabled", "touchpad/vibration_enabled",
              "left_handle/firmware_version", "right_handle/firmware_version", "left_handle/rumble_mode", "right_handle/rumble_mode",
              "btn_m1/remap", "btn_m2/remap", "button_m1", "button_m2")
HELPERS = ("inputplumber", "hhd", "steamos-manager", "powerstation")


# Bluetooth and network addresses turn up in the names of things that are connected.
ADDRESS = re.compile(r"(?i)(?<![0-9a-f])(?:[0-9a-f]{2}[:_-]){5}[0-9a-f]{2}(?![0-9a-f])|(?<=enx)[0-9a-f]{12}")


def short(text):
    return " ".join(str(text).split())[:MOST]


def tree(s, d):
    """The names of the files in a folder and one below, never what is in them."""
    names = {p[len(d) + 1:] for pattern in (f"{d}/*", f"{d}/*/*") for p in s.glob(pattern) if os.path.isfile(s.root + p)}
    return sorted(n for n in names if not n.startswith(("power/", "driver/", "subsystem/", "hidraw/", "input/", "wakeup")))


def model(s):
    return [f"{k}: {short(s.read(f'/sys/class/dmi/id/{k}'))}" for k in ("sys_vendor", "product_name", "product_family", "board_name", "bios_version")]


def leds(s):
    out = []
    for d in s.glob("/sys/class/leds/*"):
        out.append(d.rsplit("/", 1)[1])
        if any(w in d for w in ("rgb", "joystick", "status")):
            out += [f"  {n}: {short(v)}" for n in LEDS if (v := s.read(f"{d}/{n}")) is not None]
    return out


def controllers(s):
    out = []
    for d in s.glob("/sys/bus/hid/devices/*"):
        maker, product = (d.rsplit("/", 1)[1].split(".")[0].split(":") + ["", ""])[1:3]
        out.append(f"{maker}:{product}, driver {s.real(f'{d}/driver').rsplit('/', 1)[1]}: {short(', '.join(tree(s, d)))}")
        out += [f"  {n}: {short(v)}" for n in HID_VALUES if (v := s.read(f"{d}/{n}")) is not None]
    for raw in s.glob("/sys/class/hidraw/hidraw*"):
        info = dict(line.split("=", 1) for line in (s.read(f"{raw}/device/uevent") or "").splitlines() if "=" in line)
        interface = s.read(f"{s.real(f'{raw}/device').rsplit('/', 1)[0]}/bInterfaceNumber")
        out.append(f"{raw.rsplit('/', 1)[1]}: {short(info.get('HID_ID', '?'))}, interface {short(interface)}")
    return out


def gamepads(s):
    """Which gamepads there are, by number. Their names could hold a person's."""
    return [f"{e.rsplit('/', 1)[1]}: {s.read(f'{e}/device/id/vendor')}:{s.read(f'{e}/device/id/product')}"
            f"{', made by a program' if '/devices/virtual/' in s.real(e) else ''}"
            for e in s.glob("/sys/class/input/event*") if len((s.read(f"{e}/device/capabilities/key") or "").split()) >= 5]


def power(s):
    """Without the names of what is not built in: a headset's can hold its number."""
    out = []
    for d in s.glob("/sys/class/power_supply/*"):
        name = d.rsplit("/", 1)[1]
        out.append(f"{name if re.fullmatch('(BAT|AC|ADP)[A-Z0-9]*', name) else 'other'}: " + ", ".join(
            f"{n} {short(v)}" for n in ("type", "status", "capacity", "online", "charge_types", "charge_control_end_threshold")
            if (v := s.read(f"{d}/{n}")) is not None))
    return out


def modes(s):
    """Not used here. But a report from a handheld nobody has is worth gold for Steamy too."""
    out = [f"{n}: {short(v)}" for n in ("name", "choices", "profile") for d in s.glob("/sys/class/platform-profile/*") if (v := s.read(f"{d}/{n}")) is not None]
    for d in s.glob("/sys/class/firmware-attributes/*/attributes/*"):
        values = {n: s.read(f"{d}/{n}_value") for n in ("current", "min", "max", "default")}
        if any(v is not None for v in values.values()):
            out.append(f"{'/'.join(d.split('/')[4:7:2])}: " + ", ".join(f"{n} {short(v)}" for n, v in values.items() if v is not None))
    return out


def sensors(s):
    """A connected controller's sensor is called after its address, so it is only counted."""
    out = []
    for d in s.glob("/sys/class/hwmon/hwmon*"):
        files = [f for f in tree(s, d) if re.fullmatch(r"(fan|pwm)\d[a-z0-9_]*|temp\d_(input|label)|power\d_(cap|average)[a-z_]*|max_battery_charge_level", f)]
        name = s.read(f"{d}/name") or "?"
        out.append(f"{'something connected' if re.search('^hid|battery', name) else name}: " + short(", ".join(f"{f} {s.read(f'{d}/{f}')}" for f in files if "auto_point" not in f)))
    return out


def helpers(s):
    running = {s.read(p) for p in s.glob("/proc/[0-9]*/comm")}
    return [f"{h}: {'running' if h in running else 'not running'}" for h in HELPERS]


def places(s, usb):
    return [f"button channel: {hw.find_hidraw(s, usb)}", f"USB: {hw.find_usb(s, usb)}", f"vibration listening point: {bool(s.glob('/dev/usbmon*'))}"]


def write(s, data, events, usb=None):
    """Everything needed to understand a problem, and nothing about the person."""
    out = [f"Remappy Buttons report, {time.strftime('%Y-%m-%d %H:%M')}"]
    for title, part in data.items():
        out += ["", f"== {title}"]
        out += [f"{k}: {v}" for k, v in part.items()] if isinstance(part, dict) else [str(v) for v in part]
    for title, part in (("model", model), ("lights as the driver sees them", leds), ("controllers", controllers),
                        ("our controllers", lambda s: places(s, usb or hw.CONTROLLERS)), ("gamepads", gamepads),
                        ("battery and charger", power), ("power modes and watts", modes),
                        ("sensors", sensors), ("other programs", helpers)):
        out += ["", f"== {title}"]
        try:
            out += part(s) or ["none"]
        except Exception as e:           # on a device nobody has seen, anything can be missing
            out.append(f"could not read: {type(e).__name__}")
    out += ["", "== what happened"]
    out += [f"{time.strftime('%H:%M:%S', time.localtime(at))} {code} {' '.join(f'{k}={v}' for k, v in kw.items())}"
            for at, code, kw in events]
    return ADDRESS.sub("(address left out)", "\n".join(out)) + "\n"
