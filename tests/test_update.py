"""Updates and the other two apps, without a network. The last test guards the zip that is really shipped."""

import io
import json
import pathlib
import zipfile

import pytest

from remappy import update

ROOT = pathlib.Path(__file__).parent.parent
NAME = update.OURS.name
ZIP = (ROOT / "download/RemappyButtons.zip").read_bytes()
VERSION = json.loads((ROOT / "package.json").read_text())["version"]


def server(version=VERSION, data=ZIP):
    return lambda path: json.dumps({"version": version}).encode() if path == "package.json" else data


def rebuilt(change):
    """The real zip with `change(name, bytes)` applied; None drops a file."""
    out = io.BytesIO()
    with zipfile.ZipFile(io.BytesIO(ZIP)) as old, zipfile.ZipFile(out, "w") as new:
        for n in old.namelist():
            r = change(n, old.read(n))
            if r is not None:
                new.writestr(*r)
    return out.getvalue()


def called(name, key):
    """The zip as if it were another one of our apps."""
    return rebuilt(lambda n, data: (n.replace(NAME, name).replace("/remappy/", f"/{key}/"), data.replace(NAME.encode(), name.encode()) if n.endswith("plugin.json") else data))


def test_versions():
    assert update.newer("1.10.0", "1.9.9") and not update.newer("1.3.0", "1.3.0")
    assert not update.newer("1.4.0-beta", "1.3.0") and not update.newer(None, "1.3.0") and not update.newer("2.0.0", "?")


def test_an_update_of_this_app(tmp_path, monkeypatch):
    asked = []

    def get(repo, path):
        asked.append((repo, path))
        return (ROOT / path).read_bytes()
    monkeypatch.setattr(update, "_get", get)
    r = update.download(str(tmp_path), "0.9.0", NAME)
    assert r["version"] == VERSION and r["name"] == NAME and pathlib.Path(r["path"]).read_bytes() == ZIP
    assert set(asked) == {("remappy-buttons", "package.json"), ("remappy-buttons", "download/RemappyButtons.zip")}


def test_what_changed_is_only_what_is_new():
    entries = json.loads((ROOT / "changes.json").read_bytes())
    assert entries[0]["version"] == VERSION and all(v["changes"] for v in entries)      # no version without its list
    text = json.dumps([{"version": v, "date": "2026-12-22", "changes": [v]} for v in ("1.2.0", "1.1.0", "1.0.0")]).encode()
    assert [v["version"] for v in update.changes("1.0.0", "1.1.0", lambda path: text)] == ["1.1.0"]
    for bad in (b"<html>", b"[1]", b"{}"):
        assert update.changes("1.0.0", "1.1.0", lambda path: bad) == []


@pytest.mark.parametrize("key", ["steamy", "glowy"])
def test_the_other_two_apps(tmp_path, key):
    """An installed one keeps the name that Decky knows, which can be its old one."""
    app = update.APPS[key]
    for name in app.names:
        good = called(name, key)
        r = update.download(str(tmp_path), None, name, server(data=good), app)
        assert r["name"] == name and pathlib.Path(r["path"]).read_bytes() == good
    with pytest.raises(update.UpdateError, match="bad_file"):
        update.download(str(tmp_path), None, fetch=server(), app=app)        # that is us, not the other one


@pytest.mark.parametrize("code,current,fetch", [
    ("up_to_date", VERSION, server()),
    ("too_soon", "0.9.0", server(version="99.0.0")),
    ("bad_file", "0.9.0", server(data=ZIP[:5000])),
    ("bad_file", "0.9.0", server(data=b"<html>")),
    ("bad_file", "0.9.0", server(version="latest")),
    ("bad_file", "0.9.0", server(data=rebuilt(lambda n, b: None if n.endswith("index.js") else (n, b)))),
    ("bad_file", "0.9.0", server(data=rebuilt(lambda n, b: (n.replace("main.py", "../main.py"), b)))),
])
def test_bad_updates_never_reach_decky(tmp_path, code, current, fetch):
    with pytest.raises(update.UpdateError, match=code):
        update.download(str(tmp_path), current, fetch=fetch)
    assert not list(tmp_path.iterdir())


def test_the_shipped_zip_matches_the_source():
    """Fails when somebody forgets `pnpm run package`."""
    update.check_zip(ZIP, VERSION, NAME, "remappy")
    with zipfile.ZipFile(io.BytesIO(ZIP)) as z:
        files = list(ROOT.glob("py_modules/remappy/*.py"))
        assert len(files) > 10
        for f in (*(ROOT / n for n in ("main.py", "package.json", "plugin.json", "README.md")), *files):
            assert z.read(f"{NAME}/{f.relative_to(ROOT)}") == f.read_bytes(), f


def test_when_github_is_asked_again(monkeypatch):
    """Every ten minutes, also when it slept in between, and at once after a try without internet."""
    now = [1000.0]
    clocks = []
    monkeypatch.setattr(update.time, "clock_gettime", lambda clock: clocks.append(clock) or now[0])
    seen = {"latest": None, "at": None}
    assert update.due(seen)
    now[0] += update.EVERY_S - 1
    assert not update.due(seen)
    now[0] += 1
    assert update.due(seen) and not update.due(seen)
    seen["failed"] = True
    now[0] += update.RETRY_S
    assert update.due(seen)
    assert set(clocks) == {update.time.CLOCK_BOOTTIME}      # the one that goes on during sleep
