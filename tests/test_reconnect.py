"""Controllers that SteamOS has lost, with a pretend InputPlumber."""

import asyncio
import os

import decky
import pytest

from fakes import HID, put
from remappy import hw, reconnect
from remappy.reconnect import Reconnect
from test_plugin import app, run, until         # noqa: F401  (app is a fixture)

THERE = "/sys/bus/hid/devices/*:17EF:61E*/rumble_intensity"


class Plumber:
    """`cures`: does starting it again bring the controllers back?"""

    def __init__(self, monkeypatch, has=True, cures=True, active="active", file="enabled"):
        self.has, self.cures, self.active, self.file = has, cures, active, file
        self.silent, self.started = False, 0
        monkeypatch.setattr(hw, "ask", self.ask)
        monkeypatch.setattr(hw, "run", self.run)

    def ask(self, program, *args, timeout=5):
        if program == "systemctl":
            return f"LoadState=loaded\nActiveState={self.active}\nUnitFileState={self.file}\n"
        if program == "busctl" and "tree" in args and not self.silent and self.active == "active":
            return "/\n/org\n/org/shadowblip/InputPlumber\n" + "/org/shadowblip/InputPlumber/CompositeDevice0\n" * self.has + "/org/shadowblip/InputPlumber/Manager\n"
        return None

    def run(self, *args, timeout=5):
        if "try-restart" in args:
            self.started += 1
            self.has = self.has or self.cures
        return True


@pytest.fixture
def go(tmp_path, monkeypatch):
    s = hw.Sys(str(tmp_path))
    put(tmp_path, f"{HID}/rumble_intensity", "medium")

    def make(**how):
        r, p = Reconnect(s, THERE), Plumber(monkeypatch, **how)
        clock = [0.0]

        def wait(seconds, allowed=True):
            news = []
            for _ in range(int(seconds)):
                clock[0] += 1
                news.append(r.look(clock[0], allowed))
            return [n for n in news if n]
        r.stir(0)
        return r, p, wait, clock
    return make


def test_nothing_is_started_again_while_the_controllers_software_is_written(go, tmp_path):
    r, p, wait, _ = go(has=False)
    for pid, name in ((10, "bash"), (4711, "steamos-firmwar")):
        put(tmp_path, f"/proc/{pid}/comm", name + "\n")
    assert wait(120) == [] and p.started == 0 and not r.start_again()
    (tmp_path / "proc/4711/comm").write_text("fwupd\n")            # it is only waiting
    assert "started" in wait(80) and p.started == 1


def test_lost_controllers_are_connected_again_once(go):
    r, p, wait, clock = go(has=False)
    assert wait(11) == [] and wait(5) == [] and p.started == 0       # InputPlumber gets time to do it itself
    assert wait(1) == ["started"] and wait(30) == ["back"] and p.started == 1
    p.has = False
    r.stir(clock[0])
    assert wait(60) == ["lost"] and p.started == 1                   # not again within ten minutes
    for _ in range(9):
        p.has = False
        r.stir(clock[0])
        wait(601)
    assert p.started == 3                                            # and three times at most


def test_starting_again_that_does_not_help_is_not_repeated(go):
    r, p, wait, clock = go(has=False, cures=False)
    assert wait(300) == ["started", "lost"] and p.started == 1


@pytest.mark.parametrize("how", [{}, {"has": False, "active": "inactive"}, {"has": False, "file": "masked"}, {"has": False, "file": "disabled"}])
def test_what_works_or_was_switched_off_is_left_alone(go, how):
    r, p, wait, clock = go(**how)
    assert wait(60) == ([] if how else ["holds"]) and not p.started


def test_no_guesses(go, tmp_path):
    r, p, wait, clock = go(has=False)
    p.silent = True
    assert wait(60) == [] and not p.started                          # no answer proves nothing
    p.silent = False
    r.stir(clock[0])
    assert wait(60, allowed=False) == [] and not p.started
    os.remove(f"{tmp_path}{HID}/rumble_intensity")
    r.stir(clock[0])
    assert wait(60) == [] and not p.started                          # nobody is there, so nobody is lost
    put(tmp_path, f"{HID}/rumble_intensity", "medium")
    r.stir(clock[0])
    wait(14)
    p.has = True
    assert wait(60) == ["holds"] and not p.started                   # it came back by itself


def test_the_whole_app(app, monkeypatch):
    main, s = app
    decky.emitted.clear()
    monkeypatch.setattr(reconnect, "SETTLE_S", 0.2)
    monkeypatch.setattr(reconnect, "SURE_S", 0.2)
    main.WATCH_S = main.ASK_S = 0.05
    p = Plumber(monkeypatch, has=False)

    async def first(app):
        await asyncio.sleep(1)
        assert not p.started                                         # who knows whether it ever worked here
        assert (await app.get_state())["reconnect"] and (await app.get_state())["auto_reconnect"]
        assert await app.connect_controllers() and p.started == 1    # but by hand it always goes
        app.reconnect.stir(0)
        assert await until(lambda: app.settings["held"])
    run(app, first)

    async def later(app):
        p.has = False
        await app.on_resume()
        assert await until(lambda: decky.emitted) and p.started == 2 and decky.emitted == [("remappy_controllers_lost", True)]
        assert await app.set_reconnect(False)
        p.has, p.cures = False, False
        await app.on_resume()
        await asyncio.sleep(1)
        assert p.started == 2 and not await app.connect_controllers()
        assert "InputPlumber" in (await app._report())[1]
    run(app, later)
