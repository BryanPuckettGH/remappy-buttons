"""Other plugins, and what the device calls itself. Based on Steamy Legion."""

import json
import os
import platform

# Plugins that change the same things: what each one touches
RIVALS = {
    "LegionGoRemapper": "back buttons and touchpad",
    "Legion Go 2 Companion": "back buttons",
    "Armoury Tweaks": "vibration",
}


def _norm(name):
    return "".join(c for c in name.lower() if c.isalnum())


def _json(*path):
    try:
        with open(os.path.join(*path), encoding="utf-8") as f:
            data = json.load(f)
    except (OSError, ValueError):
        return {}
    return data if isinstance(data, dict) else {}


def plugins(home):
    """{name: {"on", "folder", "marks"}} for every plugin in Decky. `marks` is its package.json."""
    off = _json(home, "settings", "loader.json").get("disabled_plugins")
    off = {_norm(str(n)) for n in off} if isinstance(off, list) else set()
    folder, out = os.path.join(home, "plugins"), {}
    for d in sorted(os.listdir(folder)) if os.path.isdir(folder) else []:
        name = _json(folder, d, "plugin.json").get("name")
        if isinstance(name, str):
            out[name] = {"on": _norm(name) not in off, "folder": d, "marks": _json(folder, d, "package.json")}
    return out


def settings_of(home, *names):
    """The settings of another plugin, or {}. `names`: its name now and before, the one now first."""
    for name in names:
        if found := _json(home, "settings", name, "settings.json"):
            return found
    return {}


def rivals(s, installed):
    known = {_norm(k): (k, v) for k, v in RIVALS.items()}
    out = [{"name": known[_norm(n)][0], "controls": known[_norm(n)][1]}
           for n, p in installed.items() if p["on"] and _norm(n) in known]
    if any(s.read(p) == "hhd" for p in s.glob("/proc/[0-9]*/comm")):
        out.append({"name": "Handheld Daemon", "controls": "back buttons"})
    return out


def device(s):
    release = {k: v.strip('"') for k, _, v in (x.partition("=") for x in (s.read("/etc/os-release") or "").splitlines())}
    return {"model": s.read("/sys/class/dmi/id/product_name"),
            "bios": s.read("/sys/class/dmi/id/bios_version"),
            "os": " ".join(release.get(k, "") for k in ("NAME", "VERSION_ID", "BUILD_ID")).strip(),
            "kernel": platform.release()}
