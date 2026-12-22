"""Taking over the back buttons, the vibration and the touchpad from Glowy.

Until version 1.9 these were a part of Glowy (Glowy Legion, today Glowy Lights). Two apps must
never change the same buttons, so they are handed over in steps. Each app writes only into its own
settings, and reads those of the other:

1. A Glowy that can hand over says so in its package.json ("hands_over"). While an older one is
   switched on, this app changes nothing and asks for an update of Glowy.
2. This app copies Glowy's choices and saves "took_over".
3. Glowy sees that within seconds, takes its jobs out, and as its last step saves "moved".
4. This app sees "moved" and begins. From then on Glowy leaves the buttons alone for good.

When Glowy is switched off or not there, nobody has to be asked.
"""

from . import settings as cfg, system
from .update import APPS

GLOWY = APPS["glowy"].names                    # its name now and before
STAYS = ("sleep_dark",)                        # a light, so it stays with Glowy

FREE, OLD, WAIT, DONE = "free", "old", "wait", "done"


def look(home, installed):
    """(how far the handover is, Glowy's settings). For a moment it can be there twice, under both names."""
    glowys, theirs = [installed[n] for n in GLOWY if n in installed and installed[n]["on"]], system.settings_of(home, *GLOWY)
    if not glowys:
        return FREE, theirs
    if not all(p["marks"].get("hands_over") for p in glowys):
        return OLD, theirs
    return DONE if isinstance(theirs.get("moved"), dict) else WAIT, theirs


def choices(theirs):
    """What Glowy looked after, every value checked. "moved" has it as it was at the handover."""
    raw = theirs.get("moved") if isinstance(theirs.get("moved"), dict) else theirs
    s = cfg.clean(raw)
    # In a list of games that is not handed over yet, most only have lights of their own. Those are left out by clean().
    for k in ("pad", "originals"):
        s[k] = {n: v for n, v in s[k].items() if n not in STAYS}
    return {k: s[k] for k in ("buttons", "games", "pad", "originals", "touched", "held", "reconnect", "check")}


def holds(theirs):
    """Is there anything for this app in it? Asked about Glowy's saved settings."""
    got = choices(theirs or {})
    return bool(got["buttons"] or got["games"] or got["pad"])


def take(s, theirs):
    """Puts Glowy's choices into `s`. What was already chosen here counts more."""
    new = choices(theirs)
    s["came"] = {"buttons": len(new["buttons"]), "games": len(new["games"]), "pad": len(new["pad"])}
    for k in ("buttons", "games", "pad", "originals"):
        s[k] = {**new[k], **s[k]}
    s["touched"] = [b for b in cfg.BACK if b in (*s["touched"], *new["touched"])]
    s["held"] = s["held"] or new["held"]
    s["reconnect"] = s["reconnect"] and new["reconnect"]
    if not s["check"]:
        s["check"] = new["check"]
    if not any(s["came"].values()):
        s["came"] = None
    s["imported"] = True
