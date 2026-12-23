"""What this app can do on each handheld. Who the device is comes from devices.py.

Where the facts come from: the Linux drivers hid-lenovo-go, hid-lenovo-go-s, hid-asus-ally,
hid-msi and hid-oxp, and InputPlumber's own lists (see README). Only the original Legion Go was
ever in anybody's hands while this was written.
"""

from dataclasses import dataclass, replace

from . import hw
from .controls import CONTROLS
from .pad import BACK

LENOVO = ("17ef", ("6182", "6183", "6184", "6185", "61eb", "61ec", "61ed", "61ee"))
GO_S = ("1a86", ("e310", "e311"))
CLAW = ("0db0", ("1901", "1902", "1903"))
ALLY = ("0b05", ("1abe", "1b4c"))
OXP = ("1a86", ("fe00",))

# The back buttons: what they are called here, and what InputPlumber calls them (see plumber.py).
# Which of them there really are, InputPlumber says itself.
# On the original Legion Go M1 clicks on its own, but the controllers send RB for it (an owner's test; Lenovo's user
# guide calls it RB/M1). InputPlumber offers a place for it that nothing ever arrives at. The Legion Go 2 has a real one.
GO_BACK = {"left": {"Y1": "LeftPaddle1", "Y2": "LeftPaddle2"},
           "right": {"Y3": "RightPaddle1", "M2": "RightStickTouch", "M3": "RightPaddle2"}}
GO_2_BACK = {**GO_BACK, "right": {"Y3": "RightPaddle1", "M1": "LeftStickTouch", "M2": "RightStickTouch", "M3": "RightPaddle2"}}
GO_S_BACK = {"left": {"Y1": "LeftPaddle1"}, "right": {"Y2": "RightPaddle1"}}
STEAM_BACK = {"left": {"L4": "LeftPaddle1", "L5": "LeftPaddle2"}, "right": {"R4": "RightPaddle1", "R5": "RightPaddle2"}}     # as Steam calls them


@dataclass(frozen=True)
class Gear:
    back: dict = None           # the back buttons, which get their jobs through InputPlumber
    remap: bool = False         # where that is not used: the controllers take Lenovo's commands
    hears: bool = False         # the controllers say themselves which back button is pressed
    usb: tuple = None           # to notice controllers that come and go
    controls: str = None        # the settings of its controllers, see controls.py
    detach: bool = False        # controllers that come off, with batteries of their own
    twins: tuple = ()           # buttons that send the same as another one: ("M1", "rb")
    steam: bool = False         # Steam itself gives the back buttons their jobs, and it does that well


GO = Gear(GO_BACK, remap=True, hears=True, usb=LENOVO, controls="lenovo", detach=True, twins=(("M1", "rb"),))
# Same driver and same messages, but nobody has seen it store jobs in the controllers. So that
# stays with the original until a report says it works.
GO_2 = replace(GO, back=GO_2_BACK, remap=False, twins=())
NONE = Gear()
OTHER = Gear(STEAM_BACK)
FAMILIES = {
    "legion": Gear(GO_S_BACK, usb=GO_S, controls="go_s"),
    "ally": Gear(STEAM_BACK, usb=ALLY, controls="asus"),
    "claw": Gear(STEAM_BACK, usb=CLAW, controls="msi"),
    "onexplayer": Gear(STEAM_BACK, usb=OXP, controls="oxp"),
    "ayaneo": OTHER, "zotac": OTHER, "gpd": OTHER, "ayn": OTHER,
    "deck": Gear(steam=True),
}
MODELS = {"go1": GO, "go2": GO_2}


def of(device):
    """On a handheld nobody has described: nothing."""
    if not device["id"]:
        return NONE
    return MODELS.get(device["id"]) or FAMILIES.get(device["family"], NONE)


def for_picked(gear, s):
    """(what a handheld that somebody picked by hand may do, was it found?) Its controllers have
    to be there. So a wrong pick changes nothing. The back buttons need no such proof, because
    InputPlumber says itself whose they are. Jobs stored in the controllers stay with an original
    Legion Go that says so itself: a Legion Go 2 has controllers of the same name."""
    if not gear.controls:
        return gear, True
    if gear is GO:
        gear = replace(GO, remap=False)
    return (gear, True) if hw.find_usb(s, gear.usb) else (Gear(gear.back), False)


def can(gear, back=None):
    """For the panel: what to show, and what to leave out. `back`: the back buttons that
    InputPlumber offers, by side."""
    more = any((back or {}).values())
    if not more:
        back = {side: [b for b in BACK if BACK[b][0] == side] for side in ("left", "right")} if gear.remap else {}
    return {"remap": bool(back), "back": back, "more_jobs": more, "controls": list(CONTROLS.get(gear.controls, ())),
            "detach": gear.detach, "hears": gear.hears, "steam": gear.steam, "twins": dict(gear.twins)}
