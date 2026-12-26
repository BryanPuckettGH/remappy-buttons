"""What the person chose. One set of jobs for every game, and one for each game that got its own."""

import copy
import json
import os

from . import check
from .pad import BACK, JOBS
from .plumber import MORE

NAMES = (*BACK, "M1", "L4", "L5", "R4", "R5")
DEFAULTS = {
    "buttons": {},           # {"Y1": "a"}
    "games": {},             # {appid: {"name", "buttons"}}, only games with jobs of their own
    "pad": {},               # the controller settings chosen here
    "reconnect": True,       # connect lost controllers again by itself, see reconnect.py
    # touched, originals: what has to go back one day.
    "touched": [], "originals": {},
    "held": False,           # did InputPlumber ever have the controllers here?
    "check": {},             # what works on this handheld, see check.py
    "counted": False,        # see counter.py
    "welcomed": None,        # the handheld on which the welcome window was read
    # The handover from Glowy, see takeover.py.
    "took_over": False,      # Glowy reads this: from now on the buttons are ours
    "mine": False,           # and since this is true, they really are
    "imported": False,       # Glowy's choices were read, which happens once
    "came": None,            # what came along, until somebody has read it
}
THIS_DEVICE = ("touched", "originals", "held", "check", "welcomed", "took_over", "mine", "imported", "came", "counted")      # never part of a backup


def buttons(raw):
    """Every name that a back button has on any handheld, see gear.py."""
    return {b: j for b, j in raw.items() if b in NAMES and isinstance(j, str) and (j in JOBS or j in MORE)} if isinstance(raw, dict) else {}


def games(raw):
    return {str(appid): {"name": str(g.get("name") or "")[:100], "buttons": buttons(g["buttons"])}
            for appid, g in (raw.items() if isinstance(raw, dict) else ())
            if isinstance(g, dict) and str(appid).isdecimal() and isinstance(g.get("buttons"), dict)}


def words(raw):
    """Names and values of controller settings. Whether they mean anything is checked where they are used."""
    return {str(k): v for k, v in raw.items() if isinstance(v, str)} if isinstance(raw, dict) else {}


def clean(raw):
    s = copy.deepcopy(DEFAULTS)
    if not isinstance(raw, dict):
        return s
    s["buttons"], s["games"] = buttons(raw.get("buttons")), games(raw.get("games"))
    s["pad"], s["originals"] = words(raw.get("pad")), words(raw.get("originals"))
    s["reconnect"] = raw.get("reconnect") is not False
    s["check"] = check.clean(raw.get("check"))
    for k in ("held", "took_over", "mine", "imported", "counted"):
        s[k] = raw.get(k) is True
    if isinstance(raw.get("touched"), list):
        s["touched"] = [b for b in BACK if b in raw["touched"]]
    if isinstance(raw.get("welcomed"), str):
        s["welcomed"] = raw["welcomed"]
    came = raw.get("came")
    if isinstance(came, dict) and all(type(came.get(k)) is int for k in ("buttons", "games", "pad")):
        s["came"] = {k: came[k] for k in ("buttons", "games", "pad")}
    return s


def load(path):
    try:
        with open(path) as f:
            return clean(json.load(f))
    except (OSError, ValueError):
        return clean(None)


def save(path, s):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path + ".tmp", "w") as f:
        json.dump(s, f, indent=2)
    os.replace(path + ".tmp", path)
