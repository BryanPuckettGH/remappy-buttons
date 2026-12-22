"""A pretend Legion Go: /sys and /dev in a temp folder."""

import os

from remappy import hw

HID = "/sys/bus/hid/devices/0003:17EF:61EB.0003"


def put(root, path, value):
    full = str(root) + path
    os.makedirs(os.path.dirname(full), exist_ok=True)
    with open(full, "w") as f:
        f.write(str(value))


class FakeSys(hw.Sys):
    """Notes everything that is written."""

    def __init__(self, root):
        super().__init__(str(root))
        self.writes = []

    def write(self, path, value):
        self.writes.append((path, str(value)))
        return super().write(path, value)


def legion_go(root, product="83E1"):
    put(root, "/sys/class/dmi/id/product_name", product)
    put(root, "/sys/class/dmi/id/bios_version", "TEST")
    put(root, "/etc/os-release", 'NAME="SteamOS"\nVERSION_ID="3.9.10"\n')
    for name, value in (("rumble_intensity", "medium"), ("left_handle/rumble_mode", "standard"), ("right_handle/rumble_mode", "standard"),
                        ("left_handle/auto_sleep_time", "10"), ("right_handle/auto_sleep_time", "0"),
                        ("touchpad/enabled", "true"), ("touchpad/vibration_enabled", "true")):
        put(root, f"{HID}/{name}", value)
    usb = "/sys/bus/usb/devices/1-3"
    for k, v in (("idVendor", "17ef"), ("idProduct", "61eb"), ("busnum", "1"), ("devnum", "5")):
        put(root, f"{usb}/{k}", v)
    # hidraw1 belongs to the interface that carries every button
    for n, number in ((0, "00"), (1, "02")):
        hid = f"/sys/devices/usb1/1-3/1-3:1.{n}/0003:17EF:61EB.000{n}"
        put(root, f"/sys/devices/usb1/1-3/1-3:1.{n}/bInterfaceNumber", number)
        put(root, f"{hid}/uevent", "HID_ID=0003:000017EF:000061EB")
        os.makedirs(f"{root}/sys/class/hidraw/hidraw{n}")
        os.symlink(str(root) + hid, f"{root}/sys/class/hidraw/hidraw{n}/device")
    put(root, "/dev/hidraw0", "")
    put(root, "/dev/inputplumber/sources/hidraw1", "")   # InputPlumber moved it
    return FakeSys(root)


SENT = "dev/inputplumber/sources/hidraw1"


def commands(root):
    """What was sent to the controllers directly, in packets of 64 bytes."""
    with open(f"{root}/{SENT}", "rb") as f:
        data = f.read()
    return [data[i:i + 64] for i in range(0, len(data), 64)]


def forget(root):
    """The pretend controllers are a file that every start writes from its beginning."""
    open(f"{root}/{SENT}", "wb").close()


def report(buttons=(), sticks=(128, 128, 128, 128), triggers=(0, 0)):
    from remappy.pad import BITS
    r = bytearray(64)
    r[0], r[2] = 0x04, 0x74
    r[14:18] = bytes(sticks)
    for byte, names in BITS.items():
        r[byte] = sum(0x80 >> i for i, n in enumerate(names) if n in buttons)
    r[22:24] = bytes(triggers)
    return bytes(r)
