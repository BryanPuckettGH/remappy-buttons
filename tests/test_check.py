"""The short check of back buttons and vibration, and the welcome."""

import asyncio
import json
import time

import pytest

from fakes import commands, forget, report
from remappy import check, controls, hw, settings as cfg
from remappy.pad import BACK, job_command
from test_buttons import ITS_OWN, Pretend, jobs
from test_handhelds import deck_report, hidraw, on          # noqa: F401  (on is a fixture)
from test_plugin import app, run, until          # noqa: F401  (app is a fixture)

L3 = "\n  - gamepad:\n      button: LeftStick\n"


def test_a_way_counts_only_where_it_was_seen(app):
    main, s = app
    folder = s.home / "homebrew/settings/Remappy Buttons"
    folder.mkdir()
    (folder / "settings.json").write_text(json.dumps({"check": {"on": "83N0", "buttons": {"ok": True, "way": "stored"}}}))

    async def job(p):
        assert p.button_way is None and (await p.get_state())["check"] == {}
        assert await p.check_answer("shake", True, "steam") and not await p.check_answer("lights", True)
        assert p.settings["check"] == {"on": "83E1", "shake": {"ok": True, "way": "steam"}}
        assert (await p.get_state())["check"] == {"shake": True}
        assert await p.pick_handheld(None) and p.settings["check"]             # nothing changed, so nothing is forgotten
        assert await p.pick_handheld("go2") and p.settings["check"] == {}
    run(app, job)


# ---------------------------------------------------------------- back buttons
def test_a_back_button_is_heard_through_inputplumber(on, monkeypatch):
    k, s, go = on("RC72LA")
    ip = Pretend(monkeypatch, {0: ("ASUS ROG Ally X", ("LeftPaddle1", "RightPaddle1"))})
    hidraw(s.root, 5, "28de:1205", "02")

    def press(*names):
        with open(f"{s.root}/dev/hidraw5", "ab") as f:
            f.write(deck_report(names))

    async def job(p):
        assert await until(lambda: p.plumber.path)
        assert await p.set_button("L4", "a")
        assert (await p.get_state())["ways"] == ["plumber"] and not await p.check_heard()
        assert await p.check_buttons("plumber")
        now = jobs(ip.profiles[0])
        assert now["LeftPaddle1"] == now["RightPaddle1"] == L3
        await p.set_running_game(42, "Hades")                                     # a game that starts does not end it
        assert jobs(ip.profiles[0]) == now
        press("a")
        await asyncio.sleep(0.2)
        assert not await p.check_heard()
        press("l3")
        press()
        await asyncio.sleep(0.2)
        assert await p.check_heard()
        assert await p.check_answer("buttons", True, "plumber")
        now = jobs(ip.profiles[0])
        assert "South" in now["LeftPaddle1"] and "RightPaddle1" not in now and p.settings["buttons"] == {"L4": "a"}
        assert not await p.check_heard()
    go(job)
    assert ip.profiles[0] == ITS_OWN


def test_a_check_that_nobody_ends_ends_by_itself(app, monkeypatch):
    ip, (main, s) = Pretend(monkeypatch), app
    monkeypatch.setattr(check, "ASKING_S", 0.3)

    async def job(p):
        assert await until(lambda: p.plumber.path) and await p.check_buttons("plumber")
        for _ in range(5):
            await asyncio.sleep(0.1)
            await p.check_heard()
        assert ip.profiles[0] != ITS_OWN and p.trying                             # as long as somebody asks
        assert await until(lambda: ip.profiles[0] == ITS_OWN) and p.trying is None
        assert await p.check_buttons("plumber")                                    # and now the app is stopped in the middle
    run(app, job)
    assert ip.profiles[0] == ITS_OWN


def test_jobs_in_the_controllers_are_the_second_way(app, monkeypatch):
    ip, (main, s) = Pretend(monkeypatch), app

    async def first(p):
        assert await until(lambda: p.plumber.path) and await p.set_button("Y1", "b")
        assert (await p.get_state())["ways"] == ["plumber", "stored"]
        assert await p.check_buttons("stored")
        assert ip.profiles[0] == ITS_OWN and [m for m in commands(s.root) if m == job_command("M3", "l3")]
        await p.check_end()                                                      # not that either: everything as before
        assert commands(s.root)[-1] == job_command("M3", None) and "Remappy Y1 b" in ip.profiles[0] and p.settings["touched"] == []
        assert await p.check_buttons("stored") and await p.check_answer("buttons", True, "stored")
        assert ip.profiles[0] == ITS_OWN and job_command("Y1", "b") in commands(s.root)[-2 * len(BACK):]
    run(app, first)
    assert commands(s.root)[-1] == job_command("Y1", None) and ip.profiles[0] == ITS_OWN
    forget(s.root)

    async def later(p):
        assert await until(lambda: job_command("Y1", "b") in commands(s.root)[:2])
        can = (await p.get_state())["can"]
        assert not can["more_jobs"] and not await p.set_button("Y1", "quick") and ip.profiles[0] == ITS_OWN
        await p.check_answer("buttons", True, "plumber")
        assert await until(lambda: "Remappy Y1 b" in ip.profiles[0]) and commands(s.root)[-1] == job_command("Y1", None)
    run(app, later)


def test_buttons_that_take_no_job(app, monkeypatch):
    ip, (main, s) = Pretend(monkeypatch), app

    async def job(p):
        assert await until(lambda: p.plumber.path)
        ip.deaf = True
        monkeypatch.setattr(p.sender, "send", lambda c: False)
        assert not await p.check_buttons("plumber") and not await p.check_buttons("stored")
        assert p.trying is None and p.listening is None and p.button_way is None
    run(app, job)


# ---------------------------------------------------------------- which button is which
def test_what_a_real_legion_go_sends():
    """Recorded by the makers of InputPlumber (hid_report.rs), without the first byte that says how long it is."""
    from remappy.pad import pressed
    start = "04 3c 74 01 00 64 04 63 04 01 01 01 02 02 80 80 80 80 00 00 "
    for byte, name in (("80", "Y1"), ("20", "Y3"), ("10", "M1"), ("04", "M3")):
        assert pressed(bytes.fromhex(start + byte + " 00 00 00 02 80 00 00")) == {name}
    assert pressed(bytes.fromhex(start + "00 80 00 00 02 80 00 00")) == {"wheel"}


@pytest.mark.parametrize("names, right", (
    ({"Y1": "Y1", "Y3": "Y3"}, {}), ({"Y3": "M3", "M3": "Y3"}, {"Y3": "M3", "M3": "Y3"}), ({"Y3": "M3"}, {"Y3": "M3", "M3": "Y3"}),
    ({"Y1": "Y2", "Y2": None}, {"Y1": "Y2", "Y2": "Y1"}), ({"Y1": "M3", "Y2": "M3"}, {}), ({"Y1": "a"}, {}), ({"L4": "L4"}, {}),
    ({"Y1": "Y2", "Y2": "Y3", "Y3": None}, {"Y1": "Y2", "Y2": "Y3", "Y3": "Y1"})))
def test_what_is_learned_from_the_names(names, right):
    known = ("Y1", "Y2", "Y3", "M1", "M2", "M3")
    got = check.learned(names, known)
    assert got == right and sorted(got.get(b, b) for b in known) == sorted(known)


def test_swapped_buttons_get_the_jobs_that_were_meant(app, monkeypatch):
    ip, (main, s) = Pretend(monkeypatch), app

    def press(*names):
        with open(f"{s.root}/dev/inputplumber/sources/hidraw1", "ab") as f:
            f.write(report(names))

    async def job(p):
        assert await until(lambda: p.plumber.path) and await p.set_button("Y3", "a")
        assert "South" in jobs(ip.profiles[0])["RightPaddle1"] and not (await p.get_state())["tested"]
        assert await p.check_buttons("names") and ip.profiles[0] == ITS_OWN          # each one arrives as itself
        assert await p.check_names({"Y1": "Y1", "Y3": "M3", "M3": "Y3"})
        now = jobs(ip.profiles[0])
        assert "South" in now["RightPaddle2"] and "RightPaddle1" not in now and (await p.get_state())["tested"]
        press("M3")
        assert await until(lambda: p.held == ["Y3"])
        assert await p.check_buttons("names")                                        # once more, now without a mistake
        press("Y3")
        assert await until(lambda: p.held == ["Y3"])
        await p.check_end()                                                          # stopped: what was known counts again
        assert p.learned and "South" in jobs(ip.profiles[0])["RightPaddle2"]
        assert await p.check_names({"Y3": "Y3", "M3": "M3"}) and "South" in jobs(ip.profiles[0])["RightPaddle1"]
        assert "RightPaddle2" not in jobs(ip.profiles[0]) and not p.learned
    run(app, job)
    assert ip.profiles[0] == ITS_OWN


async def right(p):
    return (await p.get_state())["can"]["back"]["right"]


def press(s, *names):
    with open(f"{s.root}/dev/inputplumber/sources/hidraw1", "ab") as f:
        f.write(report(names))


FOUND = {"Y1": "Y1", "Y2": "Y2", "Y3": "Y3", "M2": "M2"}


def test_a_button_that_is_not_there_is_left_out(app, monkeypatch):
    ip, (main, s) = Pretend(monkeypatch), app

    async def job(p):
        assert await until(lambda: p.plumber.path) and await right(p) == ["Y3", "M2", "M3"] and not (await p.get_state())["left_out"]
        assert (await p.get_state())["can"]["twins"] == {"M1": "rb"}
        assert await p.check_names({"Y1": None}) and await right(p) == ["Y3", "M2", "M3"]          # nothing was found: that says nothing
        for lost in ({"M1": None, "M3": None}, {}):                                                # as 1.1.0 saved it, and "I can't find it"
            assert await p.check_names({**FOUND, **lost}) and await right(p) == ["Y3", "M2"]
        assert not await p.set_button("M3", "a") and await p.check_buttons("plumber")
        assert "South" not in jobs(ip.profiles[0]).get("RightPaddle2", []) and await p.check_end()
        assert await p.bring_back() and await right(p) == ["Y3", "M2", "M3"] and await p.set_button("M3", "a")
        assert await p.set_button("Y1", "b") and not await p.leave_out("M9")
        assert await p.leave_out("M3") and await right(p) == ["Y3", "M2"] and p.settings["buttons"] == {"Y1": "b"}
        assert "South" not in jobs(ip.profiles[0]).get("RightPaddle2", [])
    run(app, job)


def test_what_the_owner_says_counts_for_more_than_a_signal(app, monkeypatch):
    """The settings of a real Legion Go: 1.2.0 heard M3 once and wrote it down, and its owner has no such button."""
    ip, (main, s) = Pretend(monkeypatch), app

    async def first(p):
        assert await p.check_names({**FOUND, "M3": "M3"})
        del p.settings["check"]["gone"]                                    # as those versions left it
        p._save()
    run(app, first)

    async def then(p):
        state = await p.get_state()
        assert state["can"]["back"] == {"left": ["Y1", "Y2"], "right": ["Y3", "M2"]} and state["left_out"] and state["tested"]
        await asyncio.sleep(0.2)
        press(s, "M3", "Y3")
        assert await until(lambda: p.held == ["Y3"])                       # not even a light
        assert await right(p) == ["Y3", "M2"]
        assert await p.check_buttons("names") and await p.check_names(FOUND) and await right(p) == ["Y3", "M2"]
    run(app, then)

    async def once_more(p):
        assert await right(p) == ["Y3", "M2"] and await p.bring_back() and await right(p) == ["Y3", "M2", "M3"]
    run(app, once_more)

    async def at_last(p):
        assert await right(p) == ["Y3", "M2", "M3"]                        # taken out only once
        del p.settings["check"]["gone"]
        await p.set_button("M3", "a")
    run(app, at_last)

    async def with_a_job(p):
        assert await right(p) == ["Y3", "M2", "M3"]
    run(app, with_a_job)


# ---------------------------------------------------------------- vibration
class Busy:
    """Controllers that are busy after a change of how the vibration feels: the driver says no, and is wrong."""

    def __init__(self, s, deaf=False):
        self.s, self.deaf, self.until, self.write, self.read = s, deaf, 0, s.write, s.read
        s.write, s.read = self.take, self.say

    def take(self, path, value):
        if "rumble_mode" not in path:
            return self.write(path, value)
        if not self.deaf and time.monotonic() >= self.until:
            self.write(path, value)
        self.until = time.monotonic() + 0.4
        return False

    def say(self, path):
        return None if "/rumble_" in path and time.monotonic() < self.until else self.read(path)


def test_slow_controllers_get_their_time(app):
    main, s = app
    Busy(s)

    async def job(p):
        assert (await p.read_pad())["rumble_style"] == "standard"
        assert await p.set_pad("rumble_style", "racing") and p.pad["rumble_style"] == "racing" and p.settings["pad"] == {"rumble_style": "racing"}
        how = p.controls.how
        assert set(how) == {"left_handle/rumble_mode", "right_handle/rumble_mode"} and how["left_handle/rumble_mode"]["driver said yes"] == [False]
        assert "left_handle/rumble_mode" in (await p._report())[1]
    run(app, job)


def test_a_setting_that_is_not_taken_stays_in_the_panel(app, monkeypatch):
    main, s = app
    Busy(s, deaf=True)
    monkeypatch.setattr(controls, "SETTLE_S", 0.6)

    async def job(p):
        await p.read_pad()
        assert not await p.set_pad("rumble_style", "racing") and p.pad["rumble_style"] == "standard" and p.settings["pad"] == {}
        s.read = lambda path, read=s.read: None if "rumble" in path else read(path)          # no answer at all for a while
        assert (await p.read_pad())["rumble_style"] == "standard"
    run(app, job)


@pytest.mark.parametrize("works", (True, False))
def test_it_shakes_once_and_always_stops(app, monkeypatch, works):
    ip, (main, s) = Pretend(monkeypatch), app
    said = []
    run_, monkey = hw.run, monkeypatch

    def hear(*args, timeout=5):
        if "org.shadowblip.Output.ForceFeedback" in args:
            said.append(args[args.index("org.shadowblip.Output.ForceFeedback") + 1:])
            return works
        return run_(*args, timeout=timeout)
    monkey.setattr(hw, "run", hear)
    from remappy import plumber
    monkey.setattr(plumber, "SHAKE_S", ((0.01, 0.01), (0.02, 0)))

    async def job(p):
        assert await p.check_shake() is works
    run(app, job)
    assert said == ([("Rumble", "d", "0.8"), ("Stop",)] * 2 if works else [("Rumble", "d", "0.8")]) + [("Stop",)]


def test_without_inputplumber_steam_has_to_shake_it(on):
    k, s, go = on("Galileo")

    async def job(p):
        assert await p.check_shake() is False
    go(job)


def test_the_welcome_comes_once_for_each_handheld(app):
    async def job(p):
        assert (await p.get_state())["welcome"] and await p.welcomed() and not (await p.get_state())["welcome"]
        p.model = "83N0"
        assert (await p.get_state())["welcome"]
    run(app, job)


def test_what_was_found_out_is_not_in_a_backup():
    assert {"check", "welcomed"} <= set(cfg.THIS_DEVICE)
    s = cfg.clean({"check": {"on": "83E1", "lights": {"ok": True, "way": "driver"}, "buttons": {"ok": "yes"}, "shake": {"ok": False, "way": 5}}, "welcomed": "83E1"})
    assert s["check"] == {"on": "83E1", "shake": {"ok": False, "way": None}} and s["welcomed"] == "83E1"
    assert cfg.clean({"check": [1], "welcomed": 5})["check"] == {} and cfg.clean({"welcomed": 5})["welcomed"] is None
    assert cfg.clean(None)["check"] == {}
