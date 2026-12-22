"""Back buttons through InputPlumber, with a pretend one."""

import asyncio
import json

import pytest

from fakes import commands
from remappy import gear, hw
from remappy.pad import JOBS, job_command
from remappy.plumber import BUTTONS, MORE, NAME, SOURCE, Plumber, block, join, split
from test_plugin import app, run, until         # noqa: F401  (app is a fixture)

PATH = "/org/shadowblip/InputPlumber/CompositeDevice"
ITS_OWN = """version: 1
kind: DeviceProfile
name: Default
description: What InputPlumber starts with
mapping:
- name: LeftTop
  source_event:
    gamepad:
      button: LeftTop
  target_events:
  - gamepad:
      button: LeftPaddle1
- name: Keyboard
  source_event:
    gamepad:
      button: Keyboard
  target_events:
  - gamepad:
      button: Guide
  - gamepad:
      button: North
- name: Left Dial Clockwise
  source_event:
    gamepad:
      dial:
        name: LeftStickDial
        direction: clockwise
  target_events:
  - keyboard: KeyVolumeUp
"""
THEIRS = """- name: Somebody's idea
  source_event:
    gamepad:
      button: LeftPaddle1
  target_events:
  - keyboard: KeyF5
"""
GO = ("LeftPaddle1", "LeftPaddle2", "RightPaddle1", "RightPaddle2", "RightPaddle3", "LeftStickTouch", "RightStickTouch", "South")     # LeftStickTouch: an owner's report, although no button of the original sends it


class Pretend:
    """Speaks like busctl does. `devices`: {number: (name, buttons)}."""

    def __init__(self, monkeypatch, devices=None, active=True):
        self.devices = {0: ("Lenovo Legion Go", GO)} if devices is None else devices
        self.active, self.deaf, self.loaded = active, False, []
        self.start()
        monkeypatch.setattr(hw, "ask", self.ask)
        monkeypatch.setattr(hw, "run", self.run)

    def start(self):
        self.profiles = {n: ITS_OWN for n in self.devices}

    def ask(self, program, *args, timeout=5):
        if program == "systemctl":
            return f"LoadState=loaded\nActiveState={'active' if self.active else 'inactive'}\nUnitFileState=enabled\n"
        if program != "busctl" or not self.active or NAME not in args:
            return None
        if "tree" in args:
            return "/\n/org\n/org/shadowblip/InputPlumber\n" + "".join(f"{PATH}{n}\n" for n in self.devices) + "/org/shadowblip/InputPlumber/Manager\n"
        n = next((n for n in self.devices if f"{PATH}{n}" in args), None)
        if n is None or "--json=short" not in args:
            return None
        if args[-2:] == ("Name", "Capabilities"):
            name, buttons = self.devices[n]
            return json.dumps({"type": "s", "data": name}) + "\n" + json.dumps({"type": "as", "data": ["Gamepad:Axis:LeftStick", *(f"Gamepad:Button:{b}" for b in buttons)]}) + "\n"
        return json.dumps({"type": "s", "data": [self.profiles[n]]}) + "\n" if args[-1] == "GetProfileYaml" else None

    def run(self, *args, timeout=5):
        if "LoadProfileFromYaml" in args:
            n = next((n for n in self.devices if f"{PATH}{n}" in args), None)
            assert args[-2] == "s" and split(args[-1])
            if n is None or not self.active:
                return False
            if not self.deaf:
                self.profiles[n] = args[-1]
            self.loaded.append(args[-1])
        return True


def jobs(profile):
    """{"LeftPaddle1": the lines of what it does}"""
    return {m[1]: e.partition("  target_events:")[2] for e in split(profile)[1] if (m := SOURCE.search(e))}


def made(monkeypatch, back=gear.GO_BACK, running=True, **how):
    ip = Pretend(monkeypatch, **how)
    return ip, Plumber(back, lambda: running)


def test_only_our_lines_change(monkeypatch):
    ip, p = made(monkeypatch)
    assert p.look() is True and p.offers == {"Y1": "LeftPaddle1", "Y2": "LeftPaddle2", "Y3": "RightPaddle1", "M2": "RightStickTouch", "M3": "RightPaddle2"}
    assert p.give({}) and ip.loaded == []
    assert p.give({"Y1": "a", "M3": "rt"})
    assert ip.profiles[0].startswith(ITS_OWN) and len(ip.loaded) == 1
    assert jobs(ip.profiles[0])["LeftPaddle1"] == "\n  - gamepad:\n      button: South\n"
    assert p.give({"Y1": "a", "M3": "rt"}) and len(ip.loaded) == 1        # already so
    assert p.give({"M3": "x"}) and "LeftPaddle1" not in jobs(ip.profiles[0])
    assert p.give({}) and ip.profiles[0] == ITS_OWN
    said = len(ip.loaded)
    ip.profiles[0] = "nobody asks any more"
    assert p.give({}) and len(ip.loaded) == said


def test_what_somebody_else_made_comes_back(monkeypatch):
    ip, p = made(monkeypatch)
    ip.profiles[0] = ITS_OWN + THEIRS
    p.look()
    assert p.give({"Y1": "b"}) and "KeyF5" not in ip.profiles[0]
    assert p.give({"Y1": "nothing"}) and jobs(ip.profiles[0])["LeftPaddle1"] == " []\n"
    assert p.give({}) and ip.profiles[0] == ITS_OWN + THEIRS
    p.give({"Y1": "b"})
    ip.start()                                                      # theirs is gone, and so is ours
    assert p.give({"Y1": "b", "Y2": "a"}) and p.give({}) and ip.profiles[0] == ITS_OWN


def test_every_job_can_be_written():
    for job in (*JOBS, *MORE):
        text = block("Y1", "LeftPaddle1", job)
        head, entries = split(ITS_OWN + text)
        assert entries[-1] == text and join(head, entries) == ITS_OWN + text and Plumber.jobs(entries) == {"Y1": job}
    assert "direction: up" in block("Y1", "LeftPaddle1", "ls_up") and "name: RightTrigger" in block("Y1", "LeftPaddle1", "rt")
    assert (BUTTONS["x"], BUTTONS["y"]) == ("North", "West")


@pytest.mark.parametrize("text", ["null\n", "", "version: 1\nkind: DeviceProfile\n", "version: 1\nkind: CapabilityMap\nname: x\nmapping: []\n",
                                  "version: 1\nkind: DeviceProfile\nname: x\nmapping:\n  - odd: 1\n", ITS_OWN + "later: 1\n"])
def test_a_list_it_does_not_understand_is_left_alone(monkeypatch, text):
    ip, p = made(monkeypatch)
    ip.profiles[0] = text
    p.look()
    assert not p.give({"Y1": "a"}) and ip.loaded == [] and ip.profiles[0] == text


def test_an_empty_list(monkeypatch):
    ip, p = made(monkeypatch)
    ip.profiles[0] = empty = "version: 1\nkind: DeviceProfile\nname: x\nmapping: []\n"
    p.look()
    assert p.give({"Y1": "a"}) and ip.profiles[0].count("- name") == 1
    assert p.give({}) and ip.profiles[0] == empty


def test_a_gamepad_that_is_plugged_in_is_not_ours(monkeypatch):
    ip, p = made(monkeypatch, devices={0: ("Sony Interactive Entertainment DualSense Edge Wireless Controller", GO), 1: ("ASUS ROG Ally X", ("LeftPaddle1", "RightPaddle1"))}, back=gear.STEAM_BACK)
    assert p.look() and p.sides() == {"left": ["L4"], "right": ["R4"]}
    assert p.give({"R4": "steam", "R5": "a"}) and ip.profiles[0] == ITS_OWN and jobs(ip.profiles[1])["RightPaddle1"].endswith("button: Guide\n")
    ip, p = made(monkeypatch, devices={0: ("Microsoft X-Box 360 pad", GO)})
    assert p.look() is None and not p.give({"Y1": "a"})


def test_who_is_in_charge(monkeypatch):
    ip, p = made(monkeypatch, running=False)
    assert p.look() is False
    ip, p = made(monkeypatch, devices={})
    assert p.look() is None
    ip, p = made(monkeypatch, devices={0: ("Lenovo Legion Go", ("South",))})
    assert p.look() is False                                        # one that does not know the back buttons
    assert Plumber(None, lambda: True).look() is False
    ip, p = made(monkeypatch)
    p.look()
    ip.deaf = True                                                  # says yes and does nothing
    assert not p.give({"Y1": "a"})


# ---------------------------------------------------------------- the whole plugin
def test_the_original_uses_inputplumber(app, monkeypatch):
    ip, (_, s) = Pretend(monkeypatch), app

    async def job(p):
        assert await until(lambda: p.plumber.path)
        can = (await p.get_state())["can"]
        assert can["remap"] and can["more_jobs"] and can["back"] == {"left": ["Y1", "Y2"], "right": ["Y3", "M2", "M3"]}
        assert ip.loaded == []
        assert await p.set_button("Y1", "a") and await p.set_button("Y2", "nothing") and not await p.set_button("M1", "a")
        assert set(jobs(ip.profiles[0])) >= {"LeftPaddle1", "LeftPaddle2"}
        ip.start()                                                  # InputPlumber was started again
        await p._look_after_buttons()
        assert "Remappy Y1 a" in ip.profiles[0]
        await p.set_running_game(42, "Hades")
        assert await p.set_button("Y1", "b", "game") and "Remappy Y1 b" in ip.profiles[0]
        await p.set_running_game(None)
        assert "Remappy Y1 a" in ip.profiles[0]
        assert "'Y1': 'a'" in (await p._report())[1] or '"Y1": "a"' in (await p._report())[1]

    run(app, job)
    assert ip.profiles[0] == ITS_OWN                                # everything given back
    assert commands(s.root) == []                                        # and nothing stored in the controllers


def test_jobs_stored_by_an_older_version_are_taken_out(app, monkeypatch):
    main, s = app

    async def old(p):
        await p.set_button("Y1", "a")
        p.stopping = True
        p.task.cancel()
    run(app, old, stop=False)
    assert job_command("Y1", "a") in commands(s.root)
    ip = Pretend(monkeypatch)
    open(f"{s.root}/dev/inputplumber/sources/hidraw1", "wb").close()

    async def new(p):
        assert await until(lambda: "Remappy Y1 a" in ip.profiles[0] and not p.settings["touched"])
        assert commands(s.root) == [job_command("Y1", None)] * 2
        await p.on_resume()
    run(app, new)
    assert len(commands(s.root)) == 2


def test_while_the_controllers_are_away_nothing_is_stored(app, monkeypatch):
    ip = Pretend(monkeypatch, devices={})

    async def job(p):
        assert not await p.set_button("Y1", "a") and commands(app[1].root) == []
        ip.devices = {3: ("Lenovo Legion Go", GO)}
        ip.start()
        await p._look_after_buttons()
        assert p.buttons_ok and "Remappy Y1 a" in ip.profiles[3]
        assert await p.put_back() and ip.profiles[3] == ITS_OWN
    run(app, job)
