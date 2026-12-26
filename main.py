"""Remappy Buttons: jobs for the back buttons, vibration and touchpad of the Legion Go and
other handhelds.

This file connects Decky, the panel and py_modules/remappy.
"""

import asyncio
import copy
import functools
import os
import time
from collections import deque

import decky
from remappy import check, counter, devices, gear, goodbye, hw, pages, report, settings as cfg, system, takeover, update
from remappy.backups import Backups
from remappy.cells import Cells
from remappy.controls import OTHER, UNSURE, Controls
from remappy.gamepad import PADDLES, Gamepad
from remappy.kidmode import KidMode
from remappy.pad import BACK, JOBS, Pad, job_command
from remappy.phone import Phone
from remappy.plumber import MORE, Plumber
from remappy.reconnect import Reconnect

goodbye.patch()         # or Decky would stop this app before it has put anything back

SETTINGS = os.path.join(decky.DECKY_PLUGIN_SETTINGS_DIR, "settings.json")
RUNTIME = decky.DECKY_PLUGIN_RUNTIME_DIR
HOME = decky.DECKY_USER_HOME
VERSION = getattr(decky, "DECKY_PLUGIN_VERSION", "?")
WATCH_S = 5
COUNT_AGAIN_S = 3600    # how often it is tried to count the model, without internet
LOOK_AGAIN = 12         # times that, until the back buttons are looked at again
PANEL_S = 6             # the panel asks more often than that, so afterwards it counts as closed
FEEL_S = 0.05           # how often the back buttons are looked at while it is open
AGAIN_S = (1.5, 4)      # after waking the controllers can go and come back twice within four seconds
ASK_S = 1               # after InputPlumber was started again
LATE_S = 7              # those of a ROG Ally come back at any time and give no sign, so once more
STEAMY = update.APPS["steamy"]
NO_KID = {"on": False, "locked": False, "open_s": 0, "wait_s": 0, "forgot": False}


def parents_only(refused):
    """For everything that changes a choice: with Kid Mode on it answers `refused`."""
    def wrap(call):
        @functools.wraps(call)
        async def guarded(self, *args, **kw):
            if self._locked():
                return refused
            if self._kid_mode():
                self.kid.touch()
            return await call(self, *args, **kw)
        return guarded
    return wrap


def ours_only(refused):
    """For everything that changes the controllers: not while they are still Glowy's, see takeover.py."""
    def wrap(call):
        @functools.wraps(call)
        async def guarded(self, *args, **kw):
            return await call(self, *args, **kw) if self.settings["mine"] else refused
        return guarded
    return wrap


class Plugin:
    # ------------------------------------------------------------ start / stop
    async def _main(self):
        self.starting_over, self.events = asyncio.Lock(), deque(maxlen=200)
        await self._start()

    async def _start(self):
        self.s = hw.Sys(log=decky.logger.warning)
        self.info = system.device(self.s)
        self.picked = devices.Picked(os.path.join(decky.DECKY_HOME, "settings"), self.s.read)
        self.pick = self.picked.get()
        self.device = devices.detect(self.s.read, self.pick)
        self.gear, self.fits = gear.of(self.device), True
        if self.device["by_hand"]:
            self.gear, self.fits = gear.for_picked(self.gear, self.s)
        self.supported = self.device["id"] is not None      # False: nobody has described it, so nothing is offered
        self.controls = Controls(self.s, self.gear.controls, self.gear.usb)
        self.settings = cfg.load(SETTINGS)
        self.model = self.info["model"] or "?"
        self.game = {"appid": None, "name": None}
        self.update = {"latest": None, "at": None}
        self.plugins, self.rivals = {}, []
        self.sender = Pad(self.s, decky.logger.warning)
        self.kid = KidMode(os.path.join(decky.DECKY_HOME, "settings"))
        self.backups = Backups(update.OURS.name, self.info["model"], HOME)
        self.glowy_backups = Backups(takeover.GLOWY[0], self.info["model"], HOME, old=takeover.GLOWY[1])      # some hold buttons too
        self.phone = Phone(decky.logger.info)
        self.cells = Cells(self.s, decky.logger.info)
        self.seen_at = -1e9
        self.reconnect = Reconnect(self.s, "/sys/bus/hid/devices/*:17EF:61E*/rumble_intensity" if self.gear.detach else None, decky.logger.info)
        self.plumber = Plumber(self.gear.back, self.reconnect.running, decky.logger.info)
        self._without_m3()
        self.learned = self._learned()             # back buttons that arrive under another name here, see check.py
        self.plumber.learn(self.learned)
        self.pad = {}                 # the controllers' own settings, as last read
        self.applied = {}             # back button jobs as last stored in the controllers
        self.buttons_ok = True
        self.button_way = self._way("buttons")
        self.trying = self.listening = None        # the jobs of the back buttons while they are being checked
        self.feeling, self.held, self.sticks = None, [], [0, 0, 0, 0]         # the task that listens while the panel is open, and what it heard
        self.rb = set()               # see pad.py
        self.glowy = None             # how far the handover is
        self.stopping = False
        self.buttons_lock, self.pad_lock = asyncio.Lock(), asyncio.Lock()
        self._event("started", version=VERSION, handheld=self.device["name"], **self.info)
        self.task = None
        self.plugins = await asyncio.to_thread(system.plugins, decky.DECKY_HOME)
        self.task = asyncio.get_running_loop().create_task(self._watch())

    async def _unload(self):
        """Decky allows five seconds. The buttons go back to how they were, the choices stay saved."""
        if hasattr(self, "task"):              # or it never started
            async with self.starting_over:
                await self._stop()

    async def _stop(self):
        self.stopping = True
        if self.task:
            self.task.cancel()
        await self.phone.close()
        if self.settings["mine"] and (self.settings["touched"] or not self.plumber.clean):
            await self._apply_buttons({})
        self.sender.close()
        decky.logger.info("Stopped")

    async def _uninstall(self):
        """Decky calls this for an update too. The choices stay in the settings, and
        the next start brings them back."""
        if hasattr(self, "task") and self.settings["mine"]:
            await self._pad_back()

    async def _start_over(self):
        """Another handheld was picked, here or in one of the other apps: everything goes back, and
        starts again for that one."""
        async with self.starting_over:
            if self.stopping or not self._other_choice():
                return
            game = self.game
            if self.settings["mine"]:
                await self._pad_back()
            await self._stop()
            await self._start()
            self.game = game
            await self._apply_buttons()        # the panel asks at once which back buttons there are

    def _other_choice(self):
        """Is it another handheld than at the start? Also when controllers turned up that a pick was waiting for."""
        return self.picked.get() != self.pick or \
            not self.fits and gear.for_picked(gear.of(self.device), self.s)[1]

    @parents_only(False)
    async def pick_handheld(self, id_=None):
        """By hand, for one that is not recognized. None: the app finds out by itself again."""
        if not await asyncio.to_thread(self.picked.put, id_):
            return False
        self._event("picked", handheld=id_)
        if self._other_choice():
            self.settings["check"] = {}
            self._save()
            await self._start_over()
        return True

    async def get_makers(self):
        """Every handheld there is to pick from."""
        return devices.makers()

    def _installed(self, app):
        """The name another of our apps has in Decky here, or None. It can be its older one."""
        return next((n for n in app.names if n in self.plugins), None)

    def _kid_mode(self):
        """Steamy switches Kid Mode on and off. Without it nobody could, so then it does not count."""
        return self._installed(STEAMY) is not None

    def _locked(self):
        return self._kid_mode() and self.kid.locked()

    def _event(self, code, **kw):
        self.events.append((time.time(), code, kw))
        decky.logger.info(f"{code} {kw}")

    def _save(self):
        """Only from the main loop, so that two never get in each other's way."""
        cfg.save(SETTINGS, self.settings)

    async def unlock(self, pin: str):
        """The PIN of Kid Mode. Opens all three apps."""
        how = await asyncio.to_thread(self.kid.unlock, str(pin))
        self._event("unlock", how=how)
        return {"how": how, **self.kid.view()}

    async def lock(self):
        self.kid.lock()
        return True

    # ------------------------------------------------------------ the handover from Glowy
    async def _handover(self):
        """Whose are the buttons, Glowy's or ours? See takeover.py. True when they became ours just now."""
        now, theirs = await asyncio.to_thread(takeover.look, decky.DECKY_HOME, self.plugins)
        s, before, self.glowy = self.settings, self.glowy, now
        old = {k: s[k] for k in ("took_over", "mine", "imported")}
        if now == takeover.OLD:
            if s["mine"]:
                self._event("stepped_back")
                async with self.buttons_lock:
                    await asyncio.to_thread(self.plumber.give, {}, False)
                    if s["touched"] and self.gear.remap and await self._store_jobs({}):
                        s["touched"] = []
                await self._pad_back()
                self.pad = {}
            s["took_over"] = s["mine"] = False
        elif now == takeover.FREE and before in (takeover.OLD, takeover.WAIT) and not s["mine"]:
            return False                   # Decky takes an app away for a moment while it updates it, so look twice
        else:
            if not s["imported"]:
                takeover.take(s, theirs)
                self._event("took_over", **(s["came"] or {}))
            s["took_over"] = True
            s["mine"] = s["mine"] or now != takeover.WAIT
        if old != {k: s[k] for k in old}:
            self._save()
            self.button_way = self._way("buttons")
        return s["mine"] and not old["mine"]

    async def read_news(self):
        """Somebody has read what came along from Glowy."""
        self.settings["came"] = None
        self._save()
        return True

    # ------------------------------------------------------------ choices
    def _appid(self):
        return str(self.game["appid"]) if self.game["appid"] else None

    def _own(self):
        """This game's own jobs, or None if it has none."""
        g = self.settings["games"].get(self._appid())
        return g["buttons"] if g else None

    def _in_use(self):
        own = self._own()
        return self.settings["buttons"] if own is None else own

    def _edit(self, scope):
        """The jobs to change. A game gets its own copy the first time."""
        if scope != "game" or not self._appid():
            return self.settings["buttons"]
        return self.settings["games"].setdefault(
            self._appid(), {"name": self.game["name"] or "", "buttons": copy.deepcopy(self.settings["buttons"])})["buttons"]

    def _can(self):
        can, lost = gear.can(self.gear, None if self.button_way == "stored" else self.plumber.sides()), self._lost()
        return {**can, "back": {side: [b for b in some if b not in lost] for side, some in can["back"].items()}}

    def _lost(self):
        """Buttons that are not on this handheld: the owner says so, or the test did not find them. What the owner
        says counts for more than any signal, so they stay away until `bring_back`."""
        checked = self._checked()
        names = checked.get("names", {})
        return set(checked.get("gone", [])) | ({b for b in self._known() if not names.get(b) and b not in self.settings["buttons"]} if any(names.values()) else set())

    def _without_m3(self):
        """Once: 1.2.0 and 1.2.1 brought M3 back on the original Legion Go as soon as its signal was heard, although
        the owner of a real one says there is no such button. Not where it was given a job."""
        checked = self._checked()
        if self.device["id"] == "go1" and "names" in checked and "gone" not in checked:
            used = any("M3" in jobs for jobs in (self.settings["buttons"], *(g["buttons"] for g in self.settings["games"].values())))
            checked["gone"] = [] if used else ["M3"]
            self._save()

    @parents_only(False)
    @ours_only(False)
    async def leave_out(self, button: str):
        """There is no such button on this handheld. It loses its jobs too."""
        if button not in self._known():
            return False
        for own in (self.settings["buttons"], *(g["buttons"] for g in self.settings["games"].values())):
            own.pop(button, None)
        checked = self._checked()
        self.settings["check"] = {**checked, "on": self.model, "gone": sorted({*checked.get("gone", []), button})}
        self._save()
        self._event("left_out", button=button)
        await self._apply_buttons()
        return True

    @parents_only(False)
    async def bring_back(self):
        """All that were left out can be seen again, and the test asks for them again."""
        checked = self._checked()
        names = checked.get("names")
        self.settings["check"] = {**checked, "on": self.model, "gone": [],
                                  **({"names": {b: names.get(b) or self.learned.get(b, b) for b in self._known()}} if names else {})}
        self._save()
        self._event("brought_back")
        return True

    # ------------------------------------------------------------ watching
    async def _watch(self):
        """Glowy, controllers that come back, and other plugins."""
        usb, n = await asyncio.to_thread(self._usb), 0
        self.asleep = hw.slept()
        self.reconnect.stir(time.monotonic())
        if self.gear.detach and await asyncio.to_thread(self.reconnect.holds):
            self._held()
        await self._handover()
        await self._everything_again()
        while True:
            try:
                if hw.slept() - self.asleep > 1:       # in case Steam did not say so
                    await self.on_resume()
                now = await asyncio.to_thread(self._usb)
                if now != usb:
                    usb = now
                    self._event("controllers_changed", there=now is not None)
                    self.reconnect.stir(time.monotonic())
                    if now:
                        await self._remind_controllers()
                if self._other_choice():
                    self.changing = asyncio.get_running_loop().create_task(self._start_over())      # which ends this one
                    return
                self.plugins = await asyncio.to_thread(system.plugins, decky.DECKY_HOME)
                if await self._handover():
                    await self._everything_again()
                await self._look_for_controllers()
                if n % (LOOK_AGAIN if self.buttons_ok else 4) == 1:
                    await self._look_after_buttons()
                if n % 6 == 0:
                    self.rivals = await asyncio.to_thread(system.rivals, self.s, self.plugins)
                if n % (COUNT_AGAIN_S // WATCH_S) == LOOK_AGAIN:
                    self.counting = asyncio.get_running_loop().create_task(self._count())      # not awaited: the internet can be slow
                n += 1
            except asyncio.CancelledError:
                raise
            except Exception:
                decky.logger.exception("watch error")
            await asyncio.sleep(WATCH_S)

    async def _count(self):
        """Tells how many handhelds of each model have this app, see counter.py. Once, ever."""
        if self.settings["counted"] or not await asyncio.to_thread(counter.count, self.device["id"]):
            return
        self.settings["counted"] = True
        self._save()

    async def _everything_again(self):
        await self._apply_buttons()
        await self._pad_again()

    def _held(self):
        """InputPlumber is in charge here, so it may be started again when it loses the controllers."""
        if not self.settings["held"]:
            self.settings["held"] = True
            self._save()

    async def _look_for_controllers(self):
        """SteamOS can lose them, and then no button works. See reconnect.py."""
        s = self.settings
        news = await asyncio.to_thread(self.reconnect.look, time.monotonic(), s["reconnect"] and s["held"] and s["mine"])
        if news == "holds":
            self._held()
        elif news:
            self._event("controllers_lost", now=news)
            if news == "started":
                await self._remind_controllers()
            else:
                await decky.emit("remappy_controllers_lost", news == "back")

    def _usb(self):
        return hw.find_usb(self.s, self.gear.usb) if self.gear.usb else None

    async def _remind_controllers(self):
        self.applied, self.plumber.path = {}, None
        for pause in (*AGAIN_S, LATE_S) if self.controls.forgetful else AGAIN_S:      # only what is still missing is sent again
            await asyncio.sleep(pause)
            if self.stopping:
                return
            await self._everything_again()

    async def _look_after_buttons(self):
        """InputPlumber may have been started again, and then it knows nothing of our jobs."""
        if self.gear.back and (self._in_use() or not self.plumber.offers):
            self.plumber.path = None
            await self._apply_buttons()

    async def _apply_buttons(self, wanted=None):
        """The jobs of the back buttons, through InputPlumber or, where that is not used, stored
        in the controllers. A button that never had a job is never touched."""
        if not self.gear.back:
            return
        async with self.buttons_lock:
            there = self.plumber.path is not None or await asyncio.to_thread(self.plumber.look)
            if not self.settings["mine"]:             # looked at, but not touched
                self.buttons_ok = True
                return
            if wanted is None:
                wanted = self._in_use() if self.trying is None else self.trying
            stored = self.gear.remap and (there is False or bool(there) and self.button_way == "stored")
            if there:
                self.buttons_ok = await asyncio.to_thread(self.plumber.give, {} if stored else wanted)
                if not stored and self.settings["touched"] and await self._store_jobs({}):       # from an older version, or the check
                    self.settings["touched"] = []
                    self._save()
            if stored:
                self.buttons_ok = await self._store_jobs(wanted)
            elif not there:
                self.buttons_ok = not wanted

    async def _store_jobs(self, wanted):
        """In the controllers of a Legion Go. Sends only what changed."""
        wanted = {self.learned.get(b, b): job for b, job in wanted.items()}
        touched, ok = set(self.settings["touched"]), True
        for b in BACK:
            job = wanted.get(b)
            if not job and b not in touched or b in self.applied and self.applied[b] == job:
                continue
            if job and b not in touched:
                touched.add(b)
                self.settings["touched"] = [x for x in BACK if x in touched]
                self._save()
            # Twice, because a sleeping controller can miss the first one.
            sent = [await asyncio.to_thread(self.sender.send, job_command(b, job)) for _ in range(2)]
            if all(sent):
                self.applied[b] = job
            else:
                ok = False
            await asyncio.sleep(0.02)
        return ok

    async def _control(self, name, value):
        """One controller setting. How it was before the first change is kept."""
        if name not in self.settings["originals"]:
            before = await asyncio.to_thread(self.controls.raw, name)
            if before:
                self.settings["originals"].setdefault(name, before)
                self._save()
        return await asyncio.to_thread(self.controls.write, name, value)

    async def _pad_again(self):
        """The controller settings chosen here, after a start or a reconnect."""
        if not self.settings["mine"]:
            return
        async with self.pad_lock:
            self.controls.forget()
            now = await asyncio.to_thread(self.controls.read)
            for name, value in list(self.settings["pad"].items()):
                if name in now and (now[name] != value or name in self.controls.doubt):
                    await self._control(name, value)
        if not self.pad:
            await self.read_pad()

    async def _pad_back(self):
        async with self.pad_lock:
            for name, value in list(self.settings["originals"].items()):
                if await asyncio.to_thread(self.controls.put_back, name, value):
                    self.settings["originals"].pop(name, None)
            self._save()

    # ------------------------------------------------------------ for the panel
    async def get_state(self, scope="all"):
        s, own = self.settings, self._own()
        game = scope == "game" and self._appid() is not None
        others = {app.key: self._installed(app) for app in update.OTHERS}
        greeted = [system.settings_of(decky.DECKY_HOME, *app.names).get("welcomed") for app in update.OTHERS] if s["welcomed"] != self.model else []
        return {
            "version": VERSION, "supported": self.supported, "model": self.info["model"],
            "device": {**self.device, "fits": self.fits}, "can": self._can(),
            "game": self.game, "scope": "game" if game else "all",
            "buttons": s["buttons"] if own is None or not game else own, "own": own is not None,
            "games": [{"appid": k, "name": g["name"], "buttons": g["buttons"]} for k, g in sorted(s["games"].items(), key=lambda x: x[1]["name"].lower())],
            "pad": self.pad, "buttons_ok": self.buttons_ok, "rivals": self.rivals,
            "reconnect": self.reconnect.works, "auto_reconnect": s["reconnect"],
            "handover": "mine" if s["mine"] else self.glowy or takeover.WAIT, "came": s["came"],
            "sisters": {key: n and {"name": n, "on": self.plugins[n]["on"]} for key, n in others.items()},
            "frame": self._frame(),
            "check": {part: done["ok"] for part, done in self._checked().items() if part in check.PARTS},
            "ways": self._button_ways(), "tested": "names" in self._checked(), "left_out": bool(self._lost()),
            "welcome": s["welcomed"] != self.model, "asked": self.model in greeted,
            "kid": self.kid.view() if self._kid_mode() else NO_KID,
        }

    def _frame(self):
        self.seen_at = time.monotonic()
        if self.task and not self.stopping and (self.feeling is None or self.feeling.done()):
            self.feeling = asyncio.get_running_loop().create_task(self._feel())
        return {"held": self.held, "sticks": self.sticks, "cells": self.cells.now}

    async def get_frame(self):
        return self._frame()

    async def _feel(self):
        """While the panel is open: which back button is being pressed? It lights up in the picture. And how
        full are the batteries of controllers that come off?"""
        ears = (Pad if self.gear.hears else Gamepad)(self.s, decky.logger.info)
        ears.rb = self.rb
        cells, looked = None, -1e9
        try:
            while not self.stopping and time.monotonic() - self.seen_at < PANEL_S:
                ears.pressed = set()
                await asyncio.to_thread(ears.poll)
                heard = ears.held | ears.pressed
                if self.gear.hears:            # the controllers say it themselves
                    label = {name: b for b, name in self.learned.items()}
                else:                          # or Steam's gamepad does, as long as the button has no job here
                    label = {PADDLES[source]: b for b, source in self.plumber.offers.items() if source in PADDLES}
                held = sorted({label.get(name, name) for name in heard} - self._lost())
                if list(ears.sticks) != self.sticks:
                    self.sticks = list(ears.sticks)
                    await decky.emit("remappy_sticks", self.sticks)
                if held != self.held:
                    self.held = held
                    await decky.emit("remappy_held", held)
                if self.gear.detach and (cells is None or cells.done()) and time.monotonic() - looked > WATCH_S:
                    looked = time.monotonic()
                    cells = asyncio.get_running_loop().create_task(asyncio.to_thread(self.cells.look))
                await asyncio.sleep(FEEL_S)
        except Exception:
            decky.logger.exception("listening while the panel is open")
        finally:
            ears.close()
            self.held, self.sticks = [], [0, 0, 0, 0]

    @parents_only(False)
    @ours_only(False)
    async def set_button(self, button: str, job=None, scope="all", appid=None):
        """`appid`: the game that was meant. It may have ended while its owner was still choosing."""
        can = self._can()
        if not any(button in some for some in can["back"].values()) or job is not None and job not in JOBS and not (can["more_jobs"] and job in MORE):
            return False
        if scope == "game" and appid is not None and str(appid) != self._appid():
            game = self.settings["games"].get(str(appid))
            if game is None:
                return False
            own = game["buttons"]
        else:
            own = self._edit(scope)
        own.pop(button, None)
        if job:
            own[button] = job
        self._save()
        self._event("button", button=button, job=job, scope=scope)
        await self._apply_buttons()
        return self.buttons_ok

    @parents_only(False)
    @ours_only(False)
    async def forget_game(self, appid: str):
        """That game does what every other one does."""
        if self.settings["games"].pop(str(appid), None) is None:
            return False
        self._save()
        await self._apply_buttons()
        return True

    @parents_only(False)
    async def set_reconnect(self, on: bool):
        self.settings["reconnect"] = on is True
        self._save()
        return True

    async def read_pad(self):
        self.pad = await asyncio.to_thread(self.controls.read)
        for name in UNSURE:                       # shown only once it was chosen here
            if name in self.pad and name not in self.settings["pad"]:
                self.pad[name] = OTHER
        return self.pad

    @parents_only(False)
    @ours_only(False)
    async def set_pad(self, name: str, value: str):
        if name not in self.controls.all:
            return False
        async with self.pad_lock:
            ok = await self._control(name, value)
            if ok:
                self.settings["pad"][name] = value
                self._save()
        now = (await self.read_pad()).get(name)
        self._event("controller_setting", name=name, asked=value, now=now, ok=ok)
        return ok and now == value

    async def set_running_game(self, appid=None, name=None):
        self.game = {"appid": appid, "name": name}
        self._event("game", running=appid is not None, own=self._own() is not None)       # a report names no games
        await self._apply_buttons()
        return True

    @parents_only(False)
    @ours_only(False)
    async def put_back(self):
        """Everything the way it was before this app."""
        self.settings.update({"buttons": {}, "games": {}, "pad": {}})
        self._save()
        await self._apply_buttons()
        await self._pad_back()
        await self.read_pad()
        self._event("put_back")
        return self.buttons_ok and not any(name in self.controls.all for name in self.settings["originals"])

    # ------------------------------------------------------------ the test, see check.py
    def _checked(self):
        """What was found out on this handheld."""
        return self.settings["check"] if self.settings["check"].get("on") == self.model else {}

    def _known(self):
        return [b for some in (self.gear.back or {}).values() for b in some]

    def _learned(self):
        return check.learned(self._checked().get("names", {}), self._known())

    def _learn(self, names):
        self.learned = names
        self.plumber.learn(names)

    def _way(self, part):
        """The one that worked, or None for the usual one."""
        return self._checked().get(part, {}).get("way")

    def _button_ways(self):
        return (["plumber"] if self.plumber.offers else []) + (["stored"] if self.gear.remap else [])

    @parents_only(False)
    @ours_only(False)
    async def check_buttons(self, way: str):
        """Every back button gets the same job for a moment, or with check.NAMES none at all. False if that cannot be done."""
        self.listening, quiet = None, way == check.NAMES
        if quiet:
            self._learn({})
        else:
            self.button_way = way
        self.trying = {} if quiet else {b: check.JOB for some in self._can()["back"].values() for b in some}
        await self._apply_buttons()
        if not self.trying and not quiet or not self.buttons_ok:
            await self.check_end()
            return False
        self.listening = check.Listening(self.s)
        asyncio.get_running_loop().create_task(self._listen(self.listening))
        return True

    async def _listen(self, ears):
        while self.listening is ears and not self.stopping and await asyncio.to_thread(ears.look):
            await asyncio.sleep(check.LISTEN_S)
        ears.close()
        if self.listening is ears and not self.stopping:       # nobody asks any more
            await self.check_end()

    async def check_heard(self):
        """Did the job of a back button arrive?"""
        return bool(self.listening and self.listening.asked())

    @parents_only(False)
    async def check_shake(self):
        """False if it cannot be asked to from here. Then the panel asks Steam."""
        async with self.buttons_lock:
            return await asyncio.to_thread(self.plumber.shake)

    @parents_only(False)
    async def check_answer(self, part: str, ok: bool, way=None):
        if part not in check.PARTS:
            return False
        self.settings["check"] = {**self._checked(), "on": self.model, part: {"ok": ok is True, "way": way if ok is True and isinstance(way, str) else None}}
        self._save()
        self._event("check", part=part, ok=ok, way=way)
        await self.check_end()
        return True

    @parents_only(False)
    async def check_names(self, names: dict):
        """What each back button is on this handheld. None: it does nothing. One that is missing was not found."""
        checked = self._checked()
        self.settings["check"] = check.clean({**checked, "on": self.model, "names": names, "gone": checked.get("gone", [])})
        self._save()
        self._event("names", **self.settings["check"].get("names", {}))
        await self.check_end()
        return True

    async def check_end(self):
        """Everything as it was, in the way that is known to work."""
        self.listening = None
        names = self._learned()
        if self.trying is not None or self.button_way != self._way("buttons") or names != self.learned:
            self._learn(names)
            self.trying, self.button_way = None, self._way("buttons")
            await self._apply_buttons()
        return True

    async def welcomed(self):
        """The welcome window was read. It comes back on another handheld only."""
        self.settings["welcomed"] = self.model
        self._save()
        return True

    # ------------------------------------------------------------ backups
    async def get_backups(self):
        return {"places": await asyncio.to_thread(self.backups.places), "list": await asyncio.to_thread(self._saved)}

    def _saved(self):
        """What was saved here, and in Glowy while the buttons were a part of it. `glowy`: only to be read."""
        theirs = [b for b in self.glowy_backups.list() if b["fits"] and takeover.holds(self.glowy_backups.load(b["place"], b["name"]))]
        return sorted([{**b, "glowy": False} for b in self.backups.list()] + [{**b, "glowy": True} for b in theirs], key=lambda b: -b["saved_at"])

    async def save_backup(self, place: str, name: str):
        s = {k: v for k, v in self.settings.items() if k not in cfg.THIS_DEVICE}
        got = await asyncio.to_thread(self.backups.save, place, name, s, VERSION)
        self._event("backup_saved", ok=got is not None)
        return got

    @parents_only(False)
    @ours_only(False)
    async def restore_backup(self, place: str, name: str, glowy: bool = False):
        raw = await asyncio.to_thread((self.glowy_backups if glowy else self.backups).load, place, name)
        if raw is None:
            return False
        await self._pad_back()
        self.settings = {**cfg.clean(takeover.choices(raw) if glowy else raw), **{k: self.settings[k] for k in cfg.THIS_DEVICE}}
        self._save()
        await self._everything_again()
        await self.read_pad()
        self._event("backup_restored")
        return True

    @parents_only(False)
    async def delete_backup(self, place: str, name: str):
        return await asyncio.to_thread(self.backups.delete, place, name)

    async def connect_controllers(self):
        """For somebody whose buttons do nothing: the same by hand, on every handheld that has InputPlumber."""
        self._event("controllers_by_hand")
        if not await asyncio.to_thread(self.reconnect.start_again):
            return False
        for _ in range(10):
            await asyncio.sleep(ASK_S)
            if await asyncio.to_thread(self.reconnect.holds):
                self.task and asyncio.get_running_loop().create_task(self._remind_controllers())
                return True
        return False

    async def on_resume(self):
        self._event("woke")
        self.asleep = hw.slept()
        self.reconnect.stir(time.monotonic())
        await self._remind_controllers()

    # ------------------------------------------------------------ updates and the two other apps
    async def check_update(self, now: bool = False):
        """The panel asks this when it opens. How often GitHub itself is asked: update.due().
        With `now` at once."""
        error = None
        if update.due(self.update) or now:
            try:
                self.update["latest"] = await asyncio.to_thread(update.latest)
                self.update["failed"] = False
            except update.UpdateError as e:
                error = str(e)
                self.update["failed"] = True
        latest = self.update["latest"]
        available = update.newer(latest, VERSION)
        news = await asyncio.to_thread(update.changes, VERSION, latest) if now and available else []
        return {"latest": latest, "available": available, "error": error, "changes": news}

    @parents_only({"error": "locked"})
    async def download_app(self, who=None):
        """Downloads and checks, this app or one of the two others. Decky does the installing."""
        app = update.OURS if who is None else update.APPS.get(who)
        if app is None:
            return {"error": "not_found"}
        there = self._installed(app)
        try:
            now = VERSION if who is None else there and self.plugins[there]["marks"].get("version")
            return {**await asyncio.to_thread(update.download, RUNTIME, now or None, there, app=app), "again": there is not None}
        except update.UpdateError as e:
            self._event("download_failed", app=who, why=str(e))
            return {"error": str(e)}

    # ------------------------------------------------------------ the report
    async def close_phone(self):
        self.shared = None
        await self.phone.close()
        return True

    async def share_report(self):
        """The file on the desktop, and an address where a phone can read it."""
        self.shared = mine = object()
        path, text = await self._report()
        if self.shared is not mine:                # the window was closed meanwhile
            return {"path": path, "url": None}
        return {"path": path, "url": await self.phone.open(functools.partial(pages.report, self.device["name"], text)) if path else None}

    async def _report(self):
        s = self.settings
        data = {"device": {**self.info, "app": VERSION, "taken for": self.device["name"] or "unknown", "code": self.device["code"],
                           **({"picked by hand": True, "found by itself": self.device["found"], "controllers found": self.fits} if self.device["by_hand"] else {})},
                "what it offers": self._can(),
                "now": {"buttons_ok": self.buttons_ok, "whose buttons": "ours" if s["mine"] else "still Glowy's", "handover": self.glowy, "controllers' batteries": self.cells.now},
                "the test": {k: f"{'works' if v['ok'] else 'does not work'}, {v['way']}" if k in check.PARTS else v for k, v in self._checked().items()},
                "back buttons": self._in_use(), "games with their own": {"how many": len(s["games"])},
                "controller settings": await self.read_pad(), "chosen here": s["pad"], "how the last changes went": self.controls.how, "what came along with RB": sorted(self.rb),
                "InputPlumber": {**await asyncio.to_thread(self.reconnect.describe), **await asyncio.to_thread(self.plumber.describe)},
                "other plugins": self.rivals}
        text = await asyncio.to_thread(report.write, self.s, data, list(self.events), self.gear.usb)
        folder = os.path.join(HOME, "Desktop")
        folder = folder if os.path.isdir(folder) else HOME
        path = os.path.join(folder, time.strftime("remappy-buttons-report-%Y%m%d-%H%M%S.txt"))
        try:
            with open(path, "w") as f:
                f.write(text)
            who = os.stat(HOME)
            os.chown(path, who.st_uid, who.st_gid)
        except OSError as e:
            decky.logger.error(f"report: {e}")
            path = None
        return path, text
