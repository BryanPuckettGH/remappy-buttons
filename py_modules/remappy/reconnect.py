"""Controllers that SteamOS has lost.

A part of SteamOS called InputPlumber turns the controllers into the gamepad that games see.
When they drop off USB twice in a row, as they can after sleep, versions before 0.79.1 give up
and keep them hidden: the lights work, no button does. Starting InputPlumber again brings them
back (its issue 736). That Legion Go controllers need this, and how long to wait before
judging, was measured by the maker of Legion Go 2 Companion.

By itself this only happens where InputPlumber had the controllers before, so that somebody
who set up something else is left alone.
"""

import re

from . import hw

SERVICE, NAME = "inputplumber.service", "org.shadowblip.InputPlumber"
BUS = ("busctl", "--auto-start=no", "--no-pager")
HOLDS = re.compile(r"^\s*/org/shadowblip/InputPlumber/CompositeDevice\d+\s*$", re.M)
SETTLE_S = 12         # how long InputPlumber may take by itself after a start, sleep, or a controller that comes back
SURE_S = 5            # lost is only what is still lost so much later
SPACING_S, MOST = 600, 3
# Programs that write the controllers' own software. While one runs the controllers may drop off
# USB, and nobody may disturb them then. (fwupd itself is often just waiting, so it does not count.)
WRITERS = ("fwupdtool", "fwupdmgr", "steamos-firmwar")      # the system cuts names after 15 letters
WRITING_S = 60


class Reconnect:
    def __init__(self, s, there, log=None):
        """`there`: a pattern for a file that is only there while the controllers are."""
        self.s, self.there, self.log = s, there, log or (lambda msg: None)
        self.works = False          # is InputPlumber in charge on this handheld?
        self.due = None             # when to look next
        self.doubt = self.tried = False
        self.times = []             # when it was started again

    def running(self):
        """Not stopped, switched off or replaced by the owner. Those are never touched."""
        said = hw.ask("systemctl", "show", "--property=LoadState,ActiveState,UnitFileState", SERVICE) or ""
        state = dict(line.partition("=")[::2] for line in said.splitlines())
        self.works = (state.get("LoadState"), state.get("ActiveState")) == ("loaded", "active") and \
            not state.get("UnitFileState", "").startswith(("disabled", "masked"))
        return self.works

    def holds(self):
        """Does InputPlumber have a controller? None: it did not answer, and that proves nothing."""
        said = hw.ask(*BUS, "--list", "tree", NAME)
        return None if said is None else bool(HOLDS.search(said))

    def describe(self):
        """For the report."""
        version = hw.ask(*BUS, "get-property", NAME, "/org/shadowblip/InputPlumber/Manager", "org.shadowblip.InputManager", "Version")
        return {"running": self.running(), "version": version and version.strip(), "has the controllers": self.holds(), "started again": len(self.times)}

    def writing(self):
        return any((self.s.read(path) or "").strip() in WRITERS for path in self.s.glob("/proc/[0-9]*/comm"))

    def start_again(self):
        """Returns at once. A service that somebody stopped meanwhile stays stopped."""
        return not self.writing() and self.running() and hw.run("systemctl", "--no-block", "try-restart", SERVICE)

    def stir(self, now):
        """Something happened to the controllers, so look at them when that has settled."""
        self.due, self.doubt = now + SETTLE_S, False

    def look(self, now, allowed):
        """Called every few seconds. "holds", "started", "back" and "lost" are news, None is not."""
        if self.due is None or now < self.due:
            return None
        self.due = None
        there = bool(self.there and self.s.glob(self.there))
        holds = self.running() and self.holds()
        if holds or not there or holds is None or not self.works:
            back, self.tried, self.doubt = self.tried and bool(holds), False, False
            return "back" if back else "holds" if holds and there else None
        if self.tried:              # it did not help, and would not the next time
            self.tried = False
            return "lost"
        if not allowed:
            return None
        if not self.doubt:
            self.doubt, self.due = True, now + SURE_S
            return None
        self.doubt = False
        if self.writing():
            self.due = now + WRITING_S
            return None
        if len(self.times) >= MOST or self.times and now - self.times[-1] < SPACING_S:
            return "lost"
        self.log("InputPlumber has lost the controllers, so it is started again")
        self.times.append(now)
        if not self.start_again():
            return "lost"
        self.tried, self.due = True, now + SETTLE_S
        return "started"
