"""The buttons go from Glowy to this app, with a pretend Glowy and a pretend InputPlumber."""

import asyncio
import json
import shutil

import pytest

from fakes import HID, commands
from remappy import settings as cfg, system, takeover
from remappy.pad import job_command
from remappy.plumber import block
from test_buttons import ITS_OWN, THEIRS, Pretend
from test_plugin import app, install, run, until         # noqa: F401  (app is a fixture)

THEIR_LINE = block("Y1", "LeftPaddle1", "a").replace("Remappy", "Glowy")
CHOICES = {"lights": {"mode": "look"}, "buttons": {"Y1": "a", "M3": "steam"}, "pad": {"rumble": "low", "sleep_dark": "true"},
           "games": {"42": {"name": "Hades", "buttons": {"Y1": "b"}, "lights": {"mode": "dark"}}, "43": {"name": "Only lights", "lights": {}}},
           "originals": {"rumble": "high", "sleep_dark": "false"}, "touched": ["Y1"], "held": True, "reconnect": False, "welcomed": "83E1", "movie": "one",
           "check": {"on": "83E1", "buttons": {"ok": True, "way": "plumber"}, "lights": {"ok": True, "way": "driver"}}}


class Glowy:
    """As much of it as this app gets to see."""

    def __init__(self, s, name="Glowy Lights", hands_over=True, folder=None):
        self.s, self.name = s, name
        self.file = s.home / "homebrew/settings" / (folder or name) / "settings.json"
        self.is_there(hands_over)

    def is_there(self, hands_over=True, on=True):
        install(self.s, self.name, on, **({"hands_over": 1} if hands_over else {}))

    def says(self, **more):
        self.file.parent.mkdir(parents=True, exist_ok=True)
        self.file.write_text(json.dumps({**CHOICES, "moved": None, **more}))

    def hears(self):
        """What it looks for in our settings."""
        try:
            return json.loads((self.s.home / "homebrew/settings/Remappy Buttons/settings.json").read_text())["took_over"] is True
        except (OSError, KeyError):
            return False

    def gives(self, ip):
        ip.profiles[0] = ip.profiles[0].replace(THEIR_LINE, "")
        self.says(moved={k: CHOICES[k] for k in ("buttons", "games", "pad", "originals", "touched", "held", "reconnect", "check")}, buttons={}, games={}, pad={})


@pytest.fixture
def fast(app):
    app[0].WATCH_S = 0.05
    return app


def test_the_whole_handover(fast, monkeypatch):
    main, s = fast
    ip, glowy = Pretend(monkeypatch), Glowy(s)
    glowy.says()
    ip.profiles[0] = ITS_OWN + THEIR_LINE
    s.write(f"{HID}/rumble_intensity", "low")            # by Glowy, before it was "high"
    s.writes.clear()

    async def job(p):
        assert await until(glowy.hears)
        await asyncio.sleep(0.4)
        st = await p.get_state()
        assert st["handover"] == "wait" and ip.loaded == [] and s.writes == [] and commands(s.root) == []
        assert st["came"] == {"buttons": 2, "games": 1, "pad": 1} and st["buttons"] == {"Y1": "a", "M3": "steam"}
        assert not await p.set_button("Y1", "x") and not await p.set_pad("rumble", "off") and not await p.put_back() and not await p.check_buttons("plumber")
        await p.set_running_game(42, "Hades")
        await p.on_resume()
        assert ip.loaded == [] and ip.profiles[0] == ITS_OWN + THEIR_LINE
        await p.set_running_game(None)
        glowy.gives(ip)
        assert await until(lambda: p.settings["mine"]) and await until(lambda: "Remappy Y1 a" in ip.profiles[0])
        st = await p.get_state()
        assert st["handover"] == "mine" and "Glowy" not in ip.profiles[0] and "Remappy M3 steam" in ip.profiles[0]
        assert [(g["name"], g["buttons"]) for g in st["games"]] == [("Hades", {"Y1": "b"})]
        assert p.settings["originals"] == {"rumble": "high"} and p.settings["pad"] == {"rumble": "low"} and not p.settings["reconnect"] and p.settings["held"]
        assert p.settings["check"] == {"on": "83E1", "buttons": {"ok": True, "way": "plumber"}} and st["welcome"] and st["asked"]
        assert await p.set_button("Y1", "x") and await p.read_news() and (await p.get_state())["came"] is None
    run(fast, job)
    assert ip.profiles[0] == ITS_OWN

    async def later(p):                                   # what Glowy still has written down is never read again
        glowy.says()
        await asyncio.sleep(0.3)
        assert p.settings["mine"] and p.settings["buttons"]["Y1"] == "x" and "Remappy Y1 x" in ip.profiles[0]
        assert await p.put_back() and s.read(f"{HID}/rumble_intensity") == "high" and ip.profiles[0] == ITS_OWN
    run(fast, later)


def test_an_old_glowy_keeps_the_buttons_until_it_is_updated(fast, monkeypatch):
    main, s = fast
    ip, glowy = Pretend(monkeypatch), Glowy(s, "Glowy Legion", hands_over=False)
    glowy.says()
    ip.profiles[0] = ITS_OWN + THEIR_LINE

    async def job(p):
        await asyncio.sleep(0.4)
        st = await p.get_state()
        assert st["handover"] == "old" and not glowy.hears() and st["buttons"] == {} and st["came"] is None
        assert ip.loaded == [] and s.writes == [] and commands(s.root) == [] and not await p.set_button("Y1", "x")
        assert "whose buttons: still Glowy's" in (await p._report())[1]
        # Decky takes it away for a moment while it updates it. That is not the moment to begin.
        shutil.rmtree(s.home / "homebrew/plugins/Glowy Legion")
        p.plugins = system.plugins(str(s.home / "homebrew"))
        assert not await p._handover() and not p.settings["mine"] and not glowy.hears()
        glowy.is_there()
        assert await until(glowy.hears) and not p.settings["mine"] and ip.loaded == []
        glowy.gives(ip)
        assert await until(lambda: "Remappy Y1 a" in ip.profiles[0]) and "Glowy" not in ip.profiles[0]
    run(fast, job)
    assert ip.profiles[0] == ITS_OWN


@pytest.mark.parametrize("on", (True, False))
def test_glowy_is_switched_off_or_was_removed(fast, monkeypatch, on):
    """Nobody has to be asked. A line it left behind after a crash goes, and is never brought back."""
    main, s = fast
    ip, glowy = Pretend(monkeypatch), Glowy(s, "Glowy Legion", hands_over=False)
    glowy.says()
    if on:
        shutil.rmtree(s.home / "homebrew/plugins/Glowy Legion")
    else:
        glowy.is_there(hands_over=False, on=False)
    ip.profiles[0] = ITS_OWN + THEIR_LINE

    async def job(p):
        assert await until(lambda: "Remappy Y1 a" in ip.profiles[0]) and "Glowy" not in ip.profiles[0]
        assert p.settings["mine"] and (await p.get_state())["came"]["games"] == 1
        await p.set_button("Y1", None)
        assert "LeftPaddle1" not in ip.profiles[0].partition(ITS_OWN)[2]
    run(fast, job)
    assert ip.profiles[0] == ITS_OWN


def test_nothing_of_glowy_was_ever_there(fast, monkeypatch):
    main, s = fast
    ip = Pretend(monkeypatch)
    ip.profiles[0] = ITS_OWN + THEIRS

    async def job(p):
        assert p.settings["mine"] and (await p.get_state())["came"] is None
        assert await p.set_button("Y1", "a") and "KeyF5" not in ip.profiles[0]
    run(fast, job)
    assert ip.profiles[0] == ITS_OWN + THEIRS


def test_a_glowy_that_is_new_and_has_nothing_to_give(fast, monkeypatch):
    """Both freshly installed: it still has to say that it keeps its hands off."""
    main, s = fast
    ip, glowy = Pretend(monkeypatch), Glowy(s)

    async def job(p):
        assert await until(glowy.hears) and (await p.get_state())["handover"] == "wait"
        glowy.says(buttons={}, games={}, pad={}, moved={})
        assert await until(lambda: p.settings["mine"]) and (await p.get_state())["came"] is None
        assert await p.set_button("Y1", "a")
    run(fast, job)


def test_an_old_glowy_that_comes_back_gets_its_buttons_back(fast, monkeypatch):
    """Somebody put an older version of Glowy over the new one. It knows nothing of us, so this app steps back."""
    main, s = fast
    ip, glowy = Pretend(monkeypatch), Glowy(s)
    glowy.says(moved={**CHOICES})
    s.write(f"{HID}/rumble_intensity", "medium")

    async def job(p):
        assert await until(lambda: "Remappy Y1 a" in ip.profiles[0] and s.read(f"{HID}/rumble_intensity") == "low")
        glowy.is_there(hands_over=False)
        ip.profiles[0] = ip.profiles[0].replace(block("Y1", "LeftPaddle1", "a"), THEIR_LINE)       # it is quicker than we are
        assert await until(lambda: not p.settings["mine"]) and await until(lambda: "Remappy" not in ip.profiles[0])
        assert ip.profiles[0] == ITS_OWN + THEIR_LINE and (await p.get_state())["handover"] == "old"
        assert s.read(f"{HID}/rumble_intensity") == "high" and not glowy.hears()
        n = len(ip.loaded)
        await asyncio.sleep(0.3)
        await p.set_running_game(42, "Hades")
        assert len(ip.loaded) == n
        # and once it is updated, everything goes on with what was chosen here
        glowy.is_there()
        assert await until(lambda: "Remappy Y1 b" in ip.profiles[0]) and "Glowy" not in ip.profiles[0]
        assert await until(lambda: s.read(f"{HID}/rumble_intensity") == "low")
    run(fast, job)


def test_after_the_handover_the_new_glowy_can_come_and_go(fast, monkeypatch):
    main, s = fast
    ip, glowy = Pretend(monkeypatch), Glowy(s)
    glowy.says(moved={**CHOICES})

    async def job(p):
        assert await until(lambda: "Remappy Y1 a" in ip.profiles[0])
        n = len(ip.loaded)
        shutil.rmtree(s.home / "homebrew/plugins/Glowy Lights")
        await asyncio.sleep(0.2)
        glowy.file.unlink()                               # reinstalled, with nothing written down yet
        glowy.is_there()
        await asyncio.sleep(0.3)
        assert p.settings["mine"] and glowy.hears() and len(ip.loaded) == n and p.settings["came"]
    run(fast, job)


def test_jobs_in_the_controllers_are_handed_over_too(fast):
    """An original Legion Go without InputPlumber: Glowy takes them out, then they are stored again from here."""
    main, s = fast
    glowy = Glowy(s)
    glowy.says(moved={**CHOICES, "buttons": {"Y1": "a"}, "touched": []})

    async def job(p):
        assert await until(lambda: commands(s.root)[:2] == [job_command("Y1", "a")] * 2) and p.settings["touched"] == ["Y1"]
    run(fast, job)
    assert commands(s.root)[-2:] == [job_command("Y1", None)] * 2


def test_jobs_a_removed_glowy_left_in_the_controllers_are_taken_out(fast):
    main, s = fast
    Glowy(s, "Glowy Legion", folder="Glowy Legion").says(buttons={}, games={}, pad={}, originals={}, touched=["Y2"])
    shutil.rmtree(s.home / "homebrew/plugins/Glowy Legion")

    async def job(p):
        assert await until(lambda: commands(s.root)[:2] == [job_command("Y2", None)] * 2)
    run(fast, job)


@pytest.mark.parametrize("new,old,want", [
    ({"moved": None}, {"moved": {}}, "wait"),             # the settings under its new name count, whatever is left under the old one
    (None, {"moved": {}}, "done"), (None, None, "wait"), ({"moved": 1}, None, "wait")])
def test_where_its_settings_are(app, new, old, want):
    _, s = app
    install(s, "Glowy Legion", hands_over=1)              # updated, and Decky still calls it by its old name
    for name, what in (("Glowy Lights", new), ("Glowy Legion", old)):
        if what is not None:
            d = s.home / "homebrew/settings" / name
            d.mkdir(parents=True)
            (d / "settings.json").write_text(json.dumps(what))
    home = str(s.home / "homebrew")
    assert takeover.look(home, system.plugins(home))[0] == want


def test_two_glowys_at_once(app):
    """For a moment both are there, under the old and the new name. The one that is on counts, an old one more than a new one."""
    _, s = app
    home = str(s.home / "homebrew")
    install(s, "Glowy Legion", on=False)
    install(s, "Glowy Lights", hands_over=1)
    assert takeover.look(home, system.plugins(home))[0] == "wait"
    install(s, "Glowy Legion")
    assert takeover.look(home, system.plugins(home))[0] == "old"


@pytest.mark.parametrize("raw", [{}, {"moved": {"buttons": 3, "games": [1], "pad": "x", "originals": None, "touched": {}, "check": 7}}, {"games": {"x": {}}, "buttons": {"Y1": "party"}}])
def test_damaged_settings_of_glowy(raw):
    s = cfg.clean(None)
    takeover.take(s, raw)
    assert s == {**cfg.clean(None), "imported": True}


def test_what_was_chosen_here_counts_more():
    s = cfg.clean({"buttons": {"Y1": "x"}, "games": {"42": {"name": "Hades", "buttons": {}}}})
    takeover.take(s, CHOICES)
    assert s["buttons"] == {"Y1": "x", "M3": "steam"} and s["games"]["42"]["buttons"] == {} and s["pad"] == {"rumble": "low"}


def test_buttons_in_backups_that_glowy_made(app):
    """They can be used here, and only read. Those with nothing but lights in them are not shown."""
    _, s = app

    def saved(folder, name, **settings):
        file = s.home / "Desktop" / f"{folder} backups" / f"{name}.json"
        file.parent.mkdir(parents=True, exist_ok=True)
        file.write_text(json.dumps({"app": folder, "model": "83E1", "version": "1.9.1", "saved_at": 5, "settings": settings}))
        return file
    (s.home / "Desktop").mkdir(exist_ok=True)
    old = saved("Glowy Legion", "Summer", **{k: CHOICES[k] for k in ("lights", "buttons", "pad", "games", "movie")})
    saved("Glowy Lights", "Only lights", lights={"mode": "look"}, buttons={}, games={"43": CHOICES["games"]["43"]}, pad={"sleep_dark": "true"})

    async def job(p):
        assert await p.save_backup("device", "Mine") == "Mine"
        assert [(b["name"], b["glowy"]) for b in (await p.get_backups())["list"]] == [("Mine", False), ("Summer", True)]
        assert not await p.restore_backup("device", "Summer") and await p.restore_backup("device", "Summer", True)
        st = await p.get_state()
        assert st["buttons"] == CHOICES["buttons"] and st["handover"] == "mine" and [g["name"] for g in st["games"]] == ["Hades"]
        assert s.read(f"{HID}/rumble_intensity") == "low" and "sleep_dark" not in p.settings["pad"]
        assert not await p.delete_backup("device", "Summer") and old.exists()
    run(app, job)
