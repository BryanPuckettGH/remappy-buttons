"""The short check of back buttons and vibration, and the welcome."""

import asyncio
import json

import pytest

from fakes import commands, forget
from remappy import check, hw, settings as cfg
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


# ---------------------------------------------------------------- vibration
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
    monkey.setattr(plumber, "SHAKE_S", 0.05)

    async def job(p):
        assert await p.check_shake() is works
    run(app, job)
    assert said == [("Rumble", "d", "0.8"), ("Stop",)]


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
