"""The other handhelds, on pretend ones. handheld_sim.py answers like the Linux drivers;
it is shared with Steamy Power and Glowy Lights and copied here unchanged."""

import os

import pytest

from fakes import put
from handheld_sim import CODES, Kernel
from remappy import devices, hw
from remappy.gamepad import DECK, EVENT, PADDLES, Gamepad
from test_buttons import Pretend
from test_plugin import app, run, until         # noqa: F401  (app is a fixture)

GO = ("83E1", "83N0", "83N1")
GO_S = ("83L3", "83N6", "83Q2", "83Q3")
ALLY = ("RC71L", "RC72LA", "RC73XA", "RC73YA", "RC74XA")
CLAW = ("MS-1T41", "MS-1T42", "MS-1T52", "MS-1T8K", "MS-1T91")
DECKS = ("Jupiter", "Galileo")
PLAIN = (*DECKS, "G0A1W", "G1618-04")       # nothing in their controllers to set
Sys = hw.Sys                # the plugin's tests put a pretend one in its place


def hidraw(root, n, usb, interface):
    """A /dev/hidraw node that belongs to one part of a USB device."""
    part = f"/sys/devices/usb1/1-3/1-3:1.{n}"
    hid = f"{part}/0003:{usb.upper()}.000{n}"
    put(root, f"{part}/bInterfaceNumber", interface)
    maker, product = usb.upper().split(":")
    put(root, f"{hid}/uevent", f"HID_ID=0003:0000{maker}:0000{product}\nHID_UNIQ=SECRET-UNIQ")
    os.makedirs(f"{root}/sys/class/hidraw/hidraw{n}")
    os.symlink(f"{root}{hid}", f"{root}/sys/class/hidraw/hidraw{n}/device")
    put(root, f"/dev/hidraw{n}", "")


@pytest.fixture
def on(app, tmp_path, monkeypatch):
    """The whole plugin on another handheld."""
    main, old = app

    def swap(code, **how):
        root = tmp_path / code
        root.mkdir()
        k = Kernel(root, code, **how)
        s = k.attach(Sys(str(root)))
        s.home, s.top = old.home, root
        monkeypatch.setattr(hw, "Sys", lambda log=None: s)
        return k, s, lambda job, **kw: run((main, s), job, **kw)
    return swap


def tracked(k):
    root = k.root
    return [os.path.join(d, f)[len(root):] for d, _, files in os.walk(root + "/sys/bus/hid") for f in files if f != "report_descriptor"]


# ---------------------------------------------------------------- every one of them
@pytest.mark.parametrize("code", CODES)
def test_looking_changes_nothing_and_a_report_always_works(on, code):
    k, s, go = on(code)

    async def job(p):
        st = await p.get_state()
        await p.read_pad()
        await p.on_resume()
        return st, (await p._report())[1]
    st, text = go(job)
    assert k.log == [] and "SECRET" not in text and "could not read" not in text and "== controllers" in text
    can = st["can"]
    assert st["supported"] == (code != "UNKNOWN") == (devices.detect(s.read)["id"] is not None)
    assert can["remap"] == (code == "83E1") and can["detach"] == (code in GO) and can["steam"] == (code in DECKS)
    assert bool(can["controls"]) == (code not in PLAIN and code != "UNKNOWN") and st["device"]["tested"] == (code == "83E1")


@pytest.mark.parametrize("code", CODES)
def test_everything_comes_and_goes_without_a_trace(on, code):
    """Whatever somebody presses: no write is refused, and afterwards all is as before."""
    k, s, go = on(code)
    before = {p: k.get(p) for p in tracked(k)}

    async def job(p):
        for name, value in (await p.read_pad()).items():
            other = {"true": "false", "false": "true", "medium": "low", "standard": "fps", "100": "50", "other": "15"}[value]
            assert await p.set_pad(name, other) and (await p.read_pad())[name] == other
        await p.put_back()
        await p._uninstall()
    go(job)
    assert k.refused() == [] and {p: k.get(p) for p in tracked(k)} == before
    if code in PLAIN or code == "UNKNOWN":
        assert k.log == []


NAMES = {"go": ("Lenovo Legion Go", ("LeftPaddle1", "LeftPaddle2", "LeftStickTouch", "RightPaddle1", "RightPaddle2", "RightStickTouch"), {"left": ["Y1", "Y2"], "right": ["Y3", "M2", "M3"]}),
         "go2": ("Lenovo Legion Go 2", ("LeftPaddle1", "LeftPaddle2", "LeftStickTouch", "RightPaddle1", "RightPaddle2", "RightStickTouch"), {"left": ["Y1", "Y2"], "right": ["Y3", "M1", "M2", "M3"]}),
         "gos": ("Lenovo Legion Go S", ("LeftPaddle1", "RightPaddle1"), {"left": ["Y1"], "right": ["Y2"]}),
         "two": (None, ("LeftPaddle1", "RightPaddle1"), {"left": ["L4"], "right": ["R4"]}),
         "four": ("ZOTAC Gaming Zone", ("LeftPaddle1", "LeftPaddle2", "RightPaddle1", "RightPaddle2"), {"left": ["L4", "L5"], "right": ["R4", "R5"]})}


@pytest.mark.parametrize("code,kind", [("83E1", "go"), ("83N0", "go2"), ("83N1", "go2"), *((c, "gos") for c in GO_S), *((c, "two") for c in (*ALLY, *CLAW, "OXP-APEX", "G1618-04")), ("G0A1W", "four")])
def test_every_back_button_that_inputplumber_offers_takes_a_job(on, monkeypatch, code, kind):
    k, s, go = on(code)
    name, sources, back = NAMES[kind]
    name = name or {"RC": "ASUS ROG Ally X", "MS": "MSI Claw 8 AI+ A2VM", "OX": "ONEXPLAYER APEX", "G1": "GPD Win 4"}[code[:2]]
    ip = Pretend(monkeypatch, {0: (name, sources)})
    before = ip.profiles[0]

    async def job(p):
        assert await until(lambda: p.plumber.path)
        can = (await p.get_state())["can"]
        assert can["back"] == back and can["more_jobs"]
        for b in (b for side in back.values() for b in side):
            assert await p.set_button(b, "a") and f"Remappy {b} a" in ip.profiles[0]
        assert not await p.set_button("L4" if "Y1" in back["left"] else "Y1", "a")
    go(job)
    assert ip.profiles[0] == before and k.log == []


@pytest.mark.parametrize("code", DECKS)
def test_a_steam_deck_is_left_to_steam(on, monkeypatch, code):
    k, s, go = on(code)
    ip = Pretend(monkeypatch, {0: ("Steam Deck", ("LeftPaddle1", "LeftPaddle2", "RightPaddle1", "RightPaddle2"))})

    async def job(p):
        can = (await p.get_state())["can"]
        assert can["steam"] and can["back"] == {} and not can["remap"] and not await p.set_button("L4", "a")
    go(job)
    assert ip.loaded == [] and k.log == []


# ---------------------------------------------------------------- buttons through SteamOS's own gamepad
def deck_report(buttons=()):
    r = bytearray(64)
    r[0], r[2] = 1, 9
    for byte, names in DECK.items():
        r[byte] = sum(1 << i for i, n in enumerate(names) if n and n in buttons)
    return bytes(r)


def test_the_pretend_steam_deck_is_heard(on, tmp_path):
    k, s, go = on("83L3")
    hidraw(s.root, 5, "28de:1205", "02")
    g = Gamepad(s)
    g.poll(100.0)
    assert g.open and g.held == set()
    for report in (deck_report(["b", "l3"]), deck_report(["L4", "R5"])):
        with open(f"{s.root}/dev/hidraw5", "ab") as f:
            f.write(report)
        g.poll(101.0)
    assert g.held == {"L4", "R5"} and g.pressed == {"b", "l3", "L4", "R5"}
    g.close()


def test_the_bits_of_a_steam_deck():
    """As in the Linux driver hid-steam.c."""
    where = {n: (byte, bit) for byte, names in DECK.items() for bit, n in enumerate(names) if n}
    assert {n: where[n] for n in ("L4", "L5", "R4", "R5", "steam", "quick")} == {
        "L5": (9, 7), "R5": (10, 0), "L4": (13, 1), "R4": (13, 2), "steam": (9, 5), "quick": (14, 2)}
    assert set(PADDLES.values()) <= set(where)


def test_a_back_button_without_a_job_lights_up_too(on, monkeypatch):
    """InputPlumber hands it to Steam as one of a Steam Deck's."""
    import decky
    k, s, go = on("RC72LA")
    Pretend(monkeypatch, {0: ("ASUS ROG Ally X", ("LeftPaddle1", "RightPaddle1"))})
    hidraw(s.root, 5, "28de:1205", "02")

    async def job(p):
        assert await until(lambda: p.plumber.path)
        await p.get_frame()
        with open(f"{s.root}/dev/hidraw5", "ab") as f:
            f.write(deck_report(["R4", "a"]))
        assert await until(lambda: decky.emitted == [("remappy_held", ["R4", "a"])])
    go(job)


def test_the_pretend_xbox_gamepad_is_heard_and_other_people_s_are_not(on, tmp_path):
    k, s, go = on("RC72LA")
    for n, where in ((3, "/devices/virtual/input/input9"), (4, "/devices/usb1/1-4/input/input10")):
        put(s.root, f"/sys{where}/event{n}/dev", "13:67")
        put(s.root, f"/sys{where}/id/vendor", "045e")
        put(s.root, f"/sys{where}/capabilities/key", "7cdb000000000000 0 0 0 0")
        os.makedirs(f"{s.root}/sys/class/input", exist_ok=True)
        os.symlink(f"{s.root}/sys{where}/event{n}", f"{s.root}/sys/class/input/event{n}")
        os.symlink(f"{s.root}/sys{where}", f"{s.root}/sys{where}/event{n}/device")
        put(s.root, f"/dev/input/event{n}", "")
    g = Gamepad(s)
    g.poll(5.0)
    assert [os.path.basename(n) for n in g.open] == ["event3"]
    with open(f"{s.root}/dev/input/event3", "ab") as f:
        for kind, code, value in ((1, 0x133, 1), (3, 1, -32768), (3, 16, 1)):       # x, a stick, right
            f.write(EVENT.pack(0, 0, kind, code, value))
    g.poll(6.0)
    assert g.held == {"x", "right"} and g.sticks == (0, -4, 0, 0)          # up
    g.close()


# ---------------------------------------------------------------- the controllers' own settings
def pad_of(k):
    return "/sys/bus/hid/devices/" + os.listdir(f"{k.root}/sys/bus/hid/devices")[0]


@pytest.mark.parametrize("code", GO + GO_S)
def test_what_a_legion_go_offers(on, code):
    k, s, go = on(code)

    async def job(p):
        assert set(await p.read_pad()) == ({"touchpad"} if code in GO_S else {"rumble", "rumble_style", "touchpad", "touchpad_rumble", "auto_off"})
        if code != "83E1":                 # nothing goes to the controllers directly
            assert not await p.set_button("Y1", "a")
    go(job)


def test_full_vibration_on_an_older_steamos(on):
    """Its driver refuses more than 64, so the controllers are told themselves, again after each sleep."""
    k, s, go = on("RC72LA", older=True)
    s.sent, s.deaf = [], False

    def feature(node, data):
        s.sent.append(bytes(data))
        return not s.deaf
    s.feature = feature
    hidraw(s.root, 0, "0b05:1b4c", "00")
    file = s.glob("/sys/bus/hid/devices/*:0B05:*/vibration_intensity")[0]
    told = lambda: [d[4:6] for d in s.sent if d[:4] == bytes([0x5A, 0xD1, 6, 2]) and len(d) == 64]

    async def job(p):
        assert (await p.read_pad())["strength"] == "100"
        assert await p.set_pad("strength", "50") and k.get(file) == "50 50" and told() == []
        assert await p.set_pad("strength", "75") and k.get(file) == "64 64" and told() == [bytes([75, 75])]
        assert (await p.read_pad())["strength"] == "75"
        await p.on_resume()
        assert await until(lambda: len(told()) >= 2) and (await p.read_pad())["strength"] == "75"
        await p.put_back()
        assert told()[-1] == bytes([100, 100]) and "strength" not in p.settings["originals"]
        s.deaf = True
        assert not await p.set_pad("strength", "75")
    go(job)


def test_vibration_strength_of_an_ally(on):
    k, s, go = on("RC73XA")
    pad = pad_of(k)
    k.put(f"{pad}/vibration_intensity", "0 0")          # not set yet

    async def job(p):
        assert await p.read_pad() == {"strength": "other"}       # its light during sleep belongs to Glowy
        assert await p.set_pad("strength", "50") and k.get(f"{pad}/vibration_intensity") == "50 50"
        assert not await p.set_pad("strength", "0") and not await p.set_pad("rumble", "off") and not await p.set_pad("sleep_dark", "true")
        n = len(k.log)
        assert await p.set_pad("strength", "50") and len(k.log) == n      # said once, so nothing buzzes
        assert await p.put_back()
    go(job)
    assert k.get(f"{pad}/vibration_intensity") == "100 100"


def test_an_ally_hears_its_vibration_strength_again_after_sleep(on):
    """Its controllers forget it, while the file still shows it."""
    k, s, go = on("RC73XA")

    def told():
        return sum("vibration_intensity" in path for path, _, _ in k.log)

    async def job(p):
        await p.on_resume()
        assert not told()                                   # nothing was chosen here, so nothing is sent
        assert await p.set_pad("strength", "25") and await p.set_pad("strength", "25")
        before = told()
        await p.on_resume()
        assert told() == before + 3 and (await p.read_pad())["strength"] == "25"
        assert await p.set_pad("strength", "25") and told() == before + 3
    go(job)


def test_vibration_strength_of_a_claw_goes_back_to_two_different_sides(on):
    k, s, go = on("MS-1T52")
    pad = pad_of(k)
    k.put(f"{pad}/rumble_intensity_left", "80")

    async def job(p):
        assert (await p.read_pad())["strength"] == "other"
        assert await p.set_pad("strength", "25")
        assert (k.get(f"{pad}/rumble_intensity_left"), k.get(f"{pad}/rumble_intensity_right")) == ("25", "25")
        assert await p.put_back()
    go(job)
    assert (k.get(f"{pad}/rumble_intensity_left"), k.get(f"{pad}/rumble_intensity_right")) == ("80", "100")
