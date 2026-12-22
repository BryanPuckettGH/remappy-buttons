"""A handheld that is picked by hand, because the app does not recognize it or is wrong."""

import asyncio
import json
import os

import pytest

from remappy import devices
from test_handhelds import ALLY, CLAW, GO, GO_S, PLAIN, on, tracked          # noqa: F401  (on is a fixture)
from test_plugin import app, run, until          # noqa: F401  (app is a fixture)

RIGHT = {"83E1": "go1", "83N0": "go2", "83N6": "gos", "RC71L": "ally", "RC72LA": "ally_x", "RC73XA": "xbox_ally_x", "RC74XA": "xbox_ally_x20",
         "MS-1T52": "claw_8", "OXP-APEX": "onexplayer_apex", "Galileo": "deck_oled", "G0A1W": "zotac_zone", "G1618-04": "gpd_win_4"}
FAMILY = {code: next(i for i, group in enumerate((GO, GO_S, ALLY, CLAW, (code,))) if code in group) for code in RIGHT}


def nameless(k):
    """Somebody changed the BIOS, or the board was replaced."""
    for name in ("sys_vendor", "product_name", "board_name", "board_vendor", "product_family"):
        if k.get(f"/sys/class/dmi/id/{name}") is not None:
            k.put(f"/sys/class/dmi/id/{name}", "To be filled by O.E.M.", ro=True)


async def everything(p):
    can = (await p.get_state())["can"]
    for name, value in {"rumble": "off", "strength": "50", "touchpad": "false", "auto_off": "15"}.items():
        await p.set_pad(name, value)
    for b in ("Y1", "L4"):
        await p.set_button(b, "a")
    return can


@pytest.mark.parametrize("code", RIGHT)
def test_the_right_pick_gives_all_that_is_there(on, code):
    k, s, go = on(code)

    async def known(p):
        return (await p.get_state())["can"]
    can = go(known)
    nameless(k)
    before = {p: k.get(p) for p in tracked(k)}

    async def job(p):
        st = await p.get_state()
        assert not st["supported"] and st["device"]["found"] is None and not st["can"]["controls"]
        assert await p.pick_handheld(RIGHT[code])
        st = await p.get_state()
        assert st["supported"] and st["device"]["by_hand"] and st["device"]["fits"] and st["device"]["id"] == RIGHT[code] and not st["device"]["tested"]
        if code == "83E1":                 # its direct commands stay with one that says itself what it is
            assert st["can"] == {**can, "remap": False, "back": {}}
        else:
            assert st["can"] == can
        if can["controls"]:
            name = "touchpad" if "touchpad" in can["controls"] else "strength"
            assert await p.set_pad(name, {"touchpad": "false", "strength": "50"}[name]) and k.log
        assert await p.pick_handheld(None)
        assert not (await p.get_state())["supported"]
        assert "picked" in (await p._report())[1]
    go(job)
    assert {p: k.get(p) for p in tracked(k)} == before


@pytest.mark.parametrize("bazzite", (False, True))
@pytest.mark.parametrize("code", ["83E1", "83N6", "RC72LA", "MS-1T52", "OXP-APEX", "Galileo", "UNKNOWN"])
def test_a_wrong_pick_changes_nothing(on, code, bazzite):
    k, s, go = on(code, bazzite=bazzite)
    if code in ("83E1", "MS-1T52"):        # one of them still knows its name, so the pick wins over it
        nameless(k)

    async def job(p):
        for other, id_ in RIGHT.items():
            if FAMILY[other] == FAMILY.get(code) and FAMILY[other] < 4 or other == code:
                continue
            assert await p.pick_handheld(id_)
            st = await p.get_state()
            assert st["device"]["id"] == id_ and st["device"]["fits"] == (other in PLAIN), (code, other)
            can = await everything(p)
            assert not can["controls"] and not can["back"] and not can["remap"]
        assert await p.pick_handheld(None)
    go(job)
    assert k.log == []


def test_the_choice_of_the_other_app_counts_too(on, monkeypatch):
    k, s, go = on("RC72LA")
    nameless(k)
    import main
    monkeypatch.setattr(main, "WATCH_S", 0.1)

    async def job(p):
        await p.set_running_game(42, "Hades")
        assert devices.Picked(main.os.path.join(main.decky.DECKY_HOME, "settings"), s.read).put("ally_x")
        assert await until(lambda: p.supported and p.task and not p.starting_over.locked())
        assert p.game == {"appid": 42, "name": "Hades"} and (await p.get_state())["can"]["controls"]
        assert not await p.pick_handheld("toaster") and p.device["id"] == "ally_x"
    go(job)


def test_controllers_that_come_later(on, monkeypatch):
    k, s, go = on("83N6")
    nameless(k)
    import main
    from remappy import hw
    monkeypatch.setattr(main, "WATCH_S", 0.1)
    real, there = hw.find_usb, []
    monkeypatch.setattr(hw, "find_usb", lambda *a: real(*a) if there else None)

    async def job(p):
        assert await p.pick_handheld("gos") and not p.fits
        there.append(1)
        assert await until(lambda: p.fits) and (await p.get_state())["can"]["controls"]
    go(job)


@pytest.mark.parametrize("left", ("gos", "one of a newer version"))
def test_a_pick_that_means_nothing_here_starts_nothing_again(on, monkeypatch, left):
    """The app has learned to recognize the handheld since, or another of our apps knows one that this version does not."""
    k, s, go = on("83N6")
    import decky
    import main
    monkeypatch.setattr(main, "WATCH_S", 0.05)
    starts, start = [], main.Plugin._start

    async def count(p):
        starts.append(1)
        await start(p)
    monkeypatch.setattr(main.Plugin, "_start", count)
    ours = devices.Picked(decky.DECKY_HOME + "/settings", s.read)
    with open(ours.path, "w") as f:
        json.dump({"id": left, "on": ours.on}, f)

    async def job(p):
        await asyncio.sleep(1)
        st = await p.get_state()
        assert len(starts) == 1 and st["device"]["id"] == "gos" and not st["device"]["by_hand"] and st["can"]["controls"]
        assert await p.pick_handheld(None) and not os.path.exists(ours.path)
    go(job)


def test_stopping_in_the_middle(on):
    """Decky ends the app while it starts again for another handheld: it must not come back."""
    k, s, go = on("RC72LA")

    async def job(p):
        one = asyncio.create_task(p.pick_handheld("go2"))
        await asyncio.sleep(0)
        await p._unload()
        await one
        assert p.stopping and p.task.cancelling()
    go(job, stop=False)
