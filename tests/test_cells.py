"""The batteries in the controllers, with reports like the ones a Legion Go sends."""

import asyncio

from fakes import legion_go
from remappy.cells import Cells, cells
from test_plugin import app, run, until  # noqa: F401

ALL = 64


def report(left, left_state, right, right_state, kind=0x74):
    r = bytearray(ALL)
    r[0], r[1], r[2], r[5], r[6], r[7], r[8] = 0x04, 0x3C, kind, left, left_state, right, right_state
    r[14:18] = b"\x80\x80\x80\x80"
    return bytes(r)


def say(root, *reports):
    (root / "dev/inputplumber/sources/hidraw1").write_bytes(b"".join(reports))


def test_what_a_report_says():
    assert cells(report(82, 1, 75, 4)) == {"left": {"pct": 82, "loose": True}, "right": {"pct": 75, "loose": False}}
    assert cells(report(0, 0, 100, 3)) == {"left": None, "right": {"pct": 100, "loose": False}}
    assert cells(report(0, 1, 200, 1)) == {"left": None, "right": None}          # makes no sense, so it is not shown


def test_other_reports_are_skipped_and_one_silence_is_forgiven(tmp_path):
    c = Cells(legion_go(tmp_path))
    say(tmp_path, report(0, 0, 0, 0, kind=0x10), report(82, 1, 75, 1))
    c.look()
    assert c.now["left"]["pct"] == 82
    say(tmp_path, report(0, 0, 75, 1))
    c.look()
    assert c.now["left"]["pct"] == 82
    c.look()
    assert "left" not in c.now and c.now["right"]["pct"] == 75
    say(tmp_path)
    c.look()
    c.look()
    assert c.now == {}


def test_in_the_app(app, monkeypatch):  # noqa: F811
    main, s = app
    monkeypatch.setattr(main, "WATCH_S", 0.05)

    async def job(p):
        assert (await p.get_state())["frame"]["cells"] == {}
        say(s.top, report(12, 1, 75, 4))
        assert await until(lambda: p.cells.now)
        assert (await p.get_frame())["cells"]["left"] == {"pct": 12, "loose": True}
    run(app, job)


def test_nobody_looks(app, monkeypatch):  # noqa: F811
    main, s = app
    monkeypatch.setattr(main, "WATCH_S", 0.05)

    async def job(p):
        looks = []
        p.cells.look = lambda: looks.append(1)
        await asyncio.sleep(0.4)
        assert looks == []
        await p.get_frame()
        await asyncio.sleep(0.3)
        assert looks
    run(app, job)
