"""The whole plugin on a pretend Legion Go: what the panel asks for, and what happens."""

import asyncio
import html
import importlib
import json
import os
import re

import decky
import pytest

from fakes import HID, commands, legion_go, report
from remappy import hw, pages, phrases, settings as cfg


@pytest.fixture
def app(tmp_path, monkeypatch):
    root = tmp_path / "root"
    root.mkdir()
    s = legion_go(root)
    home = tmp_path / "home"
    (home / "homebrew/settings").mkdir(parents=True)
    decky.DECKY_PLUGIN_SETTINGS_DIR = str(home / "homebrew/settings/Remappy Buttons")
    decky.DECKY_PLUGIN_RUNTIME_DIR = str(tmp_path / "run")
    decky.DECKY_USER_HOME, decky.DECKY_HOME, decky.DECKY_PLUGIN_DIR = str(home), str(home / "homebrew"), str(tmp_path / "plugin")
    decky.emitted.clear()
    import main
    importlib.reload(main)
    main.AGAIN_S, main.LATE_S = (0.2, 0.2), 0.2
    monkeypatch.setattr(hw, "Sys", lambda log=None: s)
    monkeypatch.setattr(hw, "ask", lambda *args, timeout=5: None)       # nothing of the real device
    s.home, s.top = home, root
    return main, s


def run(app, job, stop=True):
    main, s = app

    async def go():
        p = main.Plugin()
        await p._main()
        await asyncio.sleep(0.1)
        try:
            return await job(p)
        finally:
            if stop:
                await p._unload()
    return asyncio.run(go())


async def until(ok, seconds=3):
    for _ in range(int(seconds / 0.02)):
        if ok():
            return True
        await asyncio.sleep(0.02)
    return False


def install(s, name, on=True, **marks):
    """Another plugin in Decky."""
    d = s.home / "homebrew/plugins" / name
    d.mkdir(parents=True, exist_ok=True)
    (d / "plugin.json").write_text(json.dumps({"name": name}))
    (d / "package.json").write_text(json.dumps({"version": "1.0.0", **marks}))
    path = s.home / "homebrew/settings/loader.json"
    off = set(json.loads(path.read_text())["disabled_plugins"]) if path.exists() else set()
    path.write_text(json.dumps({"disabled_plugins": sorted(off - {name} if on else off | {name})}))


def test_opening_it_changes_nothing(app):
    _, s = app

    async def job(p):
        st = await p.get_state()
        assert st["supported"] and st["handover"] == "mine" and st["buttons"] == {} and st["came"] is None
        assert st["can"]["back"] == {"left": ["Y1", "Y2"], "right": ["Y3", "M2", "M3"]} and st["sisters"] == {"steamy": None, "glowy": None}
        await p.read_pad()
        await asyncio.sleep(0.3)
        await p.on_resume()
    run(app, job)
    assert s.writes == [] and commands(s.root) == []


def test_another_model_is_left_alone(app):
    _, s = app
    with open(s.root + "/sys/class/dmi/id/product_name", "w") as f:
        f.write("Something New")

    async def job(p):
        st = await p.get_state()
        assert not st["supported"] and st["can"]["back"] == {} and st["can"]["controls"] == []
        assert not await p.set_button("Y1", "a") and not await p.set_pad("rumble", "off")
        await p.put_back()
        await p._uninstall()
    run(app, job)
    assert s.writes == [] and commands(s.root) == []


def test_games_have_their_own(app):
    _, s = app

    async def job(p):
        await p.set_button("Y1", "b")
        await p.set_running_game(42, "Hades")
        assert (await p.get_state("game"))["own"] is False
        assert await p.set_button("Y1", "a", "game")
        assert (await p.get_state("all"))["buttons"] == {"Y1": "b"}
        st = await p.get_state("game")
        assert st["buttons"] == {"Y1": "a"} and st["own"] is True and st["scope"] == "game"
        await p.set_running_game(None, None)
        assert (await p.get_state("game"))["scope"] == "all"
        assert [(g["appid"], g["name"], g["buttons"]) for g in (await p.get_state())["games"]] == [("42", "Hades", {"Y1": "a"})]
        await p.set_running_game(42, "Hades")
        assert not await p.forget_game("43") and await p.forget_game("42") and (await p.get_state())["games"] == []
    run(app, job)
    jobs = [(c[4], c[5], c[6]) for c in commands(s.root)][::2]
    assert jobs == [(3, 0x1C, 0x13), (3, 0x1C, 0x12), (3, 0x1C, 0x13), (3, 0x1C, 0x12), (3, 0x1C, 0x13), (3, 0x1C, 0)]


def test_a_game_can_have_no_jobs_at_all(app):
    _, s = app

    async def job(p):
        await p.set_button("Y1", "b")
        await p.set_running_game(42, "Hades")
        assert await p.set_button("Y1", None, "game") and (await p.get_state("game"))["buttons"] == {}
        assert commands(s.root)[-1][6] == 0
    run(app, job)

    async def later(p):
        assert (await p.get_state())["games"] == [{"appid": "42", "name": "Hades", "buttons": {}}]
    run(app, later)


def test_only_touched_buttons_are_written_and_go_back(app):
    _, s = app

    async def job(p):
        assert await p.set_button("M3", "rb")
        assert not await p.set_button("M1", "a") and not await p.set_button("Y1", "fly")
    run(app, job)
    sent = commands(s.root)
    assert {(c[4], c[5]) for c in sent} == {(4, 0x22)}
    assert [c[6] for c in sent] == [0x18, 0x18, 0, 0]


def test_controller_settings_and_an_update(app):
    """Decky calls _uninstall for updates as well: the next start brings the choice back."""
    _, s = app
    read = lambda: s.read(f"{HID}/rumble_intensity")

    async def job(p):
        assert await p.set_pad("rumble", "high") and read() == "high"
        assert await p.set_pad("rumble", "low")
        assert not await p.set_pad("rumble", "enormous") and not await p.set_pad("nonsense", "1")
        await p._uninstall()
    run(app, job)
    assert read() == "medium"

    async def after(p):
        assert await until(lambda: read() == "low")
        assert await p.put_back() and read() == "medium"
    run(app, after)

    async def later(p):
        await asyncio.sleep(0.2)
        assert read() == "medium"
    run(app, later)


def test_controllers_that_turn_off(app):
    """0 is also what the driver says for a controller that did not answer, so it is neither shown nor put back."""
    _, s = app
    read = lambda: [s.read(f"{HID}/{side}_handle/auto_sleep_time") for side in ("left", "right")]

    async def job(p):
        assert (await p.read_pad())["auto_off"] == "other" and read() == ["10", "0"]
        assert await p.set_pad("auto_off", "15") and read() == ["15", "15"]
        assert (await p.get_state())["pad"]["auto_off"] == "15"
        assert not await p.set_pad("auto_off", "other") and not await p.set_pad("auto_off", "7")
        assert await p.put_back()
        assert read() == ["10", "15"] and (await p.read_pad())["auto_off"] == "other"
    run(app, job)


def test_a_file_that_takes_nothing(tmp_path, monkeypatch):
    """Some drivers answer 0. Asking again and again would never end."""
    from fakes import put
    put(tmp_path, "/sys/x", "long ago")
    s, asked = hw.Sys(str(tmp_path)), []
    assert s.write("/sys/x", "new") and s.read("/sys/x") == "new" and not s.write("/sys/y", "new")
    monkeypatch.setattr(hw.os, "write", lambda fd, data: asked.append(data) or 0)
    assert not s.write("/sys/x", "dynamic") and asked == [b"dynamic"]


def test_controllers_reconnect(app):
    _, s = app

    async def job(p):
        await p.set_button("Y1", "a")
        await p.set_pad("rumble", "high")
        n = len(commands(s.root))
        s.write(f"{HID}/rumble_intensity", "medium")
        await p.on_resume()
        assert len(commands(s.root)) == n + 2 and s.read(f"{HID}/rumble_intensity") == "high"
    run(app, job)


# ---------------------------------------------------------------- the picture in the panel
def test_the_sticks_move(app):
    main, s = app

    def move(*sticks, buttons=()):
        with open(f"{s.root}/dev/inputplumber/sources/hidraw1", "ab") as f:
            f.write(report(buttons, sticks))

    async def job(p):
        await p.get_frame()
        await asyncio.sleep(0.2)
        decky.emitted.clear()
        move(128, 0, 255, 140)                                       # left one up, right one to the right
        assert await until(lambda: decky.emitted == [("remappy_sticks", [0, -4, 4, 0])])
        assert (await p.get_frame())["sticks"] == [0, -4, 4, 0]
        move(120, 131, 128, 128, buttons=["rb"])                     # at rest, never quite in the middle
        assert await until(lambda: ("remappy_sticks", [0, 0, 0, 0]) in decky.emitted and p.held == ["rb"])
        assert "== what came along with RB" in (await p._report())[1] and len(p.rb) == 1
    run(app, job)


def test_a_pressed_back_button_lights_up(app, monkeypatch):
    main, s = app
    monkeypatch.setattr(main, "PANEL_S", 0.6)

    def press(*names):
        with open(f"{s.root}/dev/inputplumber/sources/hidraw1", "ab") as f:
            f.write(report(names))

    async def job(p):
        press("Y1")
        await asyncio.sleep(0.3)
        assert decky.emitted == [] and p.feeling is None             # nobody looks, so nobody listens
        assert (await p.get_frame())["held"] == []
        await asyncio.sleep(0.2)
        decky.emitted.clear()            # the pretend controllers are a file that is read from its beginning
        press("a", "Y1", "M3")
        assert await until(lambda: decky.emitted == [("remappy_held", ["M3", "Y1", "a"])])
        assert (await p.get_frame())["held"] == ["M3", "Y1", "a"]
        press("wheel")
        assert await until(lambda: decky.emitted[1:] == [("remappy_held", ["wheel"])])
        press("Y2")
        press()                                                      # shorter than one look
        assert await until(lambda: decky.emitted[2:4] == [("remappy_held", ["Y2"]), ("remappy_held", [])])
        assert await until(lambda: p.feeling.done())                 # the panel is closed
        press("Y1")
        await p.get_state()
        assert not p.feeling.done() and p.held == []
    run(app, job)


# ---------------------------------------------------------------- the report
async def web(url, method="GET", data=b""):
    host, port = url.split("/")[2].split(":")
    r, w = await asyncio.open_connection(host, int(port))
    w.write(f"{method} /{url.split('/', 3)[3]} HTTP/1.1\r\nHost: x\r\nContent-Length: {len(data)}\r\n\r\n".encode() + data)
    head, _, body = (await r.read()).partition(b"\r\n\r\n")
    w.close()
    return int(head.split()[1]), body


def test_the_report_from_a_phone(app):
    _, s = app

    async def job(p):
        p.phone.address = lambda: "127.0.0.1"
        got = await p.share_report()
        code, page = await web(got["url"])
        text = html.unescape(page.decode())
        with open(got["path"]) as f:
            said = f.read()
        assert code == 200 and "83E1" in said and said.strip() in text and "remappy-buttons" in text and "lowy" not in page.decode()
        for path, method in (("file", "PUT"), ("", "POST"), ("../", "GET")):
            assert (await web(got["url"] + path, method, b"GIF89a"))[0] == 404         # this one takes nothing
        assert (await web(got["url"].replace(p.phone.key, "guess")))[0] == 404
        await p.close_phone()
        with pytest.raises(OSError):
            await web(got["url"])
        p.phone.address = lambda: None
        got = await p.share_report()
        assert os.path.exists(got["path"]) and got["url"] is None
    run(app, job)


def test_the_phone_pages():
    page = pages.report("Legion <Go>", '{"a": "</textarea><script>FORM DEVICE TEXT"}')
    assert page.count("</textarea>") == 1 and "Legion &lt;Go&gt;" in page and "&lt;script&gt;FORM DEVICE TEXT" in page
    assert not [n for n in ("BODY", "LOGO", "SAY", "LANGUAGE", "[", "{d}") if n in page.split("<main>")[1].replace('["', "")]
    with open("src/logo.tsx") as f:
        ours = f.read().split("export function GlowyLogo")[0]
    assert all(d in pages.LOGO for d in re.findall(r' d="([^"]+)"', ours))                     # the logo is the same everywhere


@pytest.mark.parametrize("wish,language", [
    ("es-MX,es;q=0.9,en;q=0.8", "es"), ("nl,de-AT;q=0.9", "de"), ("pt-PT", "pt"), ("zh-CN,zh;q=0.9", "zh"), ("zh-Hans-SG", "zh"), ("zh-TW,zh-HK;q=0.8,en", "en"),
    ("sv", "en"), ("", "en"), (None, "en"), (";;,,-", "en")])
def test_the_phone_is_answered_in_its_language(wish, language):
    assert phrases.pick(wish) == language


def test_every_language_of_the_phone_pages_is_complete():
    for name, words in phrases.LANGUAGES.items():
        assert words.keys() == phrases.EN.keys(), name
        assert all(("{d}" in words[k]) == ("{d}" in v) for k, v in phrases.EN.items()), name
        page = pages.report(None, "TEXT", name)
        assert f'lang="{name}"' in page and not re.search(r"[>\"]\[[a-z_0-9]+\]", page) and "{d}" not in page, name
        assert json.loads(re.search(r"words=({[^}]*});", page)[1])
    with open("src/strings/index.ts") as f:
        assert set(re.search(r"LANGUAGES[^{]*{([^}]*)}", f.read())[1].replace(" ", "").split(",")) == set(phrases.LANGUAGES)     # both sides know the same


def test_report_has_no_personal_data(app):
    _, s = app

    async def job(p):
        await p.set_running_game(1145360, "Secret Game")
        await p.set_button("Y1", "a", "game")
        return (await p._report())[1]
    text = run(app, job)
    assert "83E1" in text and str(s.home) not in text and "Secret" not in text and "1145360" not in text and "Glowy" not in text


# ---------------------------------------------------------------- backups, damaged settings
def test_backups(app):
    _, s = app

    async def job(p):
        await p.set_button("Y1", "a")
        await p.set_pad("rumble", "high")
        await p.set_running_game(7, "Celeste")
        await p.set_button("Y2", "b", "game")
        await p.set_running_game(None)
        assert await p.save_backup("device", "Weekend / one") == "Weekend one"
        await p.put_back()
        assert s.read(f"{HID}/rumble_intensity") == "medium"
        assert [b["name"] for b in (await p.get_backups())["list"]] == ["Weekend one"]
        assert await p.restore_backup("device", "Weekend one")
        st = await p.get_state()
        assert st["buttons"] == {"Y1": "a"} and st["games"][0]["buttons"] == {"Y1": "a", "Y2": "b"} and s.read(f"{HID}/rumble_intensity") == "high"
        file = next((s.home).glob("Remappy Buttons backups/*.json"))
        kept = json.loads(file.read_text())["settings"]
        assert not kept.keys() & set(cfg.THIS_DEVICE) and kept["games"]["7"]["name"] == "Celeste"
        file.write_text(file.read_text().replace('"a"', '"fly"'))
        assert await p.restore_backup("device", "Weekend one")
        st = await p.get_state()
        assert st["buttons"] == {} and st["handover"] == "mine" and p.settings["took_over"]
        assert not await p.restore_backup("device", "../x") and await p.delete_backup("device", "Weekend one")
    run(app, job)


def test_damaged_settings(app, tmp_path):
    for raw in ("", "[]", '{"buttons": {"Y1": ["a"], "Z9": "a"}, "games": {"x": 1, "5": {"buttons": 3}, "6": {"buttons": {"Y1": "b", "Y2": 4}}}, "pad": [1], "came": {"buttons": "x"}, "touched": 7, "mine": "yes"}'):
        (tmp_path / "x.json").write_text(raw)
        s = cfg.load(str(tmp_path / "x.json"))
        assert s["buttons"] == {} and s["pad"] == {} and s["came"] is None and s["touched"] == [] and s["mine"] is False
        json.dumps(s)
    assert s["games"] == {"6": {"name": "", "buttons": {"Y1": "b"}}}


# ---------------------------------------------------------------- the other apps, Kid Mode
def test_other_plugins(app):
    _, s = app
    install(s, "LegionGoRemapper")
    install(s, "Armoury Tweaks", on=False)
    install(s, "Steamy Legion", on=False)
    install(s, "Glowy Lights", hands_over=1)

    async def job(p):
        assert await until(lambda: p.rivals)
        st = await p.get_state()
        assert [r["name"] for r in st["rivals"]] == ["LegionGoRemapper"]
        assert st["sisters"] == {"steamy": {"name": "Steamy Legion", "on": False}, "glowy": {"name": "Glowy Lights", "on": True}}
    run(app, job)


def test_the_welcome_was_seen_in_another_app(app):
    _, s = app

    async def job(p):
        st = await p.get_state()
        assert st["welcome"] and not st["asked"]
        d = s.home / "homebrew/settings/Steamy Legion"
        d.mkdir(parents=True)
        (d / "settings.json").write_text('{"welcomed": "83E1"}')
        assert (await p.get_state())["asked"]
        assert await p.welcomed() and not (await p.get_state())["welcome"]
    run(app, job)

    async def later(p):
        assert not (await p.get_state())["welcome"]
    run(app, later)


@pytest.mark.parametrize("name", ("Steamy Legion", "Steamy Power"))
def test_kid_mode(app, tmp_path, monkeypatch, name):
    _, s = app
    from remappy import kidmode
    monkeypatch.setattr(kidmode, "RUN", str(tmp_path / "run"))
    os.makedirs(tmp_path / "run")
    now = [1000.0]
    steamy = kidmode.KidMode(str(s.home / "homebrew/settings"), lambda: now[0])
    steamy.setup("2468")
    steamy.lock()

    async def alone(p):                 # without Steamy nobody could open it again: nothing may be locked
        assert await p.set_button("Y1", "b") and not (await p.get_state())["kid"]["on"]
    run(app, alone)
    install(s, name)

    async def job(p):
        p.kid.clock = lambda: now[0]
        before = json.dumps(p.settings)
        assert (await p.get_state())["kid"] == {"on": True, "locked": True, "open_s": 0, "wait_s": 0, "forgot": False}
        assert not await p.set_button("Y1", "a") and not await p.put_back() and not await p.set_pad("rumble", "off")
        assert not await p.set_reconnect(False) and not await p.forget_game("1") and not await p.pick_handheld("go2")
        assert not await p.restore_backup("device", "x") and not await p.delete_backup("device", "x") and not await p.check_buttons("stored")
        assert (await p.download_app("glowy")) == {"error": "locked"}
        assert json.dumps(p.settings) == before
        await p.set_running_game(5, "Game")           # the buttons still follow the game
        assert (await p.unlock("0000"))["how"] == "wrong"
        assert (await p.unlock("2468"))["how"] == "open" and await p.set_button("Y1", "a") and not steamy.locked()
        now[0] += 290
        assert await p.set_button("Y1", "b")          # each change keeps it open
        now[0] += 290
        assert await p.set_button("Y1", "a")
        now[0] += 301
        assert not await p.set_button("Y1", "b")
        await p.unlock("2468")
        await p.lock()
        assert steamy.locked()
    run(app, job)


def test_every_change_is_locked_by_kid_mode(app):
    """A new call that changes something must not be forgotten."""
    main, _ = app
    with open(main.__file__) as f:
        text = f.read()
    changes = re.findall(r"((?:^    @\w+\(.*\)\n)*)^    async def ([a-z]\w*)\(", text, re.M)
    free = {"unlock", "lock", "read_news", "get_state", "get_frame", "get_makers", "read_pad", "set_running_game", "check_heard", "check_end", "welcomed",
            "get_backups", "save_backup", "connect_controllers", "on_resume", "check_update", "close_phone", "share_report"}
    assert {name for marks, name in changes if "parents_only" not in marks} == free


def test_a_game_that_ends_while_its_owner_is_choosing(app):
    async def job(p):
        await p.set_button("Y1", "b")
        for appid in (42, 43):
            await p.set_running_game(appid, "Hades")
            if appid == 42:
                await p.set_button("Y2", "x", "game", appid)
        await p.set_running_game(None)
        assert await p.set_button("Y1", "a", "game", 42) and not await p.set_button("Y1", "a", "game", 43)
        assert p.settings["buttons"] == {"Y1": "b"} and p.settings["games"]["42"]["buttons"] == {"Y1": "a", "Y2": "x"} and "43" not in p.settings["games"]
    run(app, job)


def test_a_report_nobody_waits_for_is_not_shown(app):
    async def job(p):
        writing = asyncio.ensure_future(p.share_report())
        await asyncio.sleep(0)
        await p.close_phone()
        assert (await writing)["url"] is None and p.phone.server is None
    run(app, job)


def test_no_id_twice_on_the_phone_page():
    from remappy import pages
    page = pages.report("Legion Go", "text")
    ids = re.findall(r'\bid="([^"]+)"', page if isinstance(page, str) else page.decode())
    assert len(ids) == len(set(ids)) and "report" in ids


def test_put_back_does_not_wait_for_another_handheld(app):
    async def job(p):
        p.settings["originals"]["strength"] = "100 100"         # a drive that was in a ROG Ally before
        assert await p.put_back() and p.settings["originals"] == {"strength": "100 100"}
        assert (await p.get_state())["pad"]                       # read without being asked
    run(app, job)


def test_the_model_is_counted_once(app, monkeypatch):
    main, s = app
    main.WATCH_S, main.LOOK_AGAIN, main.COUNT_AGAIN_S = 0.02, 1, 0.1
    asked, there = [], [False]
    monkeypatch.setattr(main.counter, "count", lambda model: asked.append(model) or there[0])

    async def job(p):
        await asyncio.sleep(0.5)
        assert len(asked) >= 2 and p.settings["counted"] is False       # no internet: again later
        there[0] = True
        await asyncio.sleep(0.3)
        n = len(asked)
        await asyncio.sleep(0.3)
        assert len(asked) == n and p.settings["counted"] is True
    run(app, job)

    async def update(p):
        await asyncio.sleep(0.3)
        assert p.settings["counted"] is True
    n = len(asked)
    run(app, update)
    assert len(asked) == n and set(asked) == {"go1"}


def test_only_the_model_goes_to_github():
    from remappy import counter
    sent = []

    class Answer:
        def __enter__(self): return self
        def __exit__(self, *e): pass
        def read(self, n): return b"counted: go1\n"

    def fetch(request, **kw):
        sent.append(request)
        return Answer()
    assert counter.count("go1", fetch) and not counter.count("go1")
    assert sent[0].full_url == "https://github.com/BryanPuckettGH/remappy-buttons/releases/download/handheld-count/go1.txt"
    assert sent[0].data is None and list(sent[0].headers) == ["User-agent"]
    assert counter.address("something new").endswith("/other.txt")
