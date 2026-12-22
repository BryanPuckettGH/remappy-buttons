"""Decky hangs up before it asks an app to stop. The socket below is cut down from
Decky's own (localplatform/localsocket.py): it reads a closed line without any pause."""

import asyncio
import signal
import sys
import types

from remappy import goodbye


class UnixSocket:
    active = True

    async def _read_single_line(self, reader):
        try:
            return (await reader.readuntil()).decode()
        except asyncio.IncompleteReadError as e:
            return e.partial.decode()

    async def listen(self, reader, heard):
        while self.active and len(heard) < 1000:
            heard.append(await self._read_single_line(reader))


def hang_up(patched, seconds, monkeypatch, parent=lambda: 7):
    socket = type("UnixSocket", (UnixSocket,), {"_read_single_line": UnixSocket._read_single_line})
    module = types.ModuleType("decky_loader.localplatform.localsocket")
    module.UnixSocket = socket
    monkeypatch.setitem(sys.modules, module.__name__, module)
    monkeypatch.setattr(goodbye.os, "getppid", parent)
    kills, heard = [], []
    monkeypatch.setattr(goodbye.os, "kill", lambda pid, sig: kills.append(sig))
    monkeypatch.setattr(goodbye, "ALONE_S", 2)

    async def go():
        assert not patched or goodbye.patch()
        reader = asyncio.StreamReader()
        reader.feed_data(b'{"uninstall": true}\n')
        reader.feed_eof()
        task = asyncio.create_task(socket().listen(reader, heard))
        await asyncio.sleep(seconds)
        task.cancel()
    asyncio.run(go())
    return heard, kills


def test_the_fault_is_real(monkeypatch):
    heard, _ = hang_up(False, 0, monkeypatch)
    assert len(heard) == 1000                    # nothing else got a turn in between


def test_what_was_said_is_still_heard_and_then_it_waits(monkeypatch):
    heard, kills = hang_up(True, 0.1, monkeypatch)
    assert heard == ['{"uninstall": true}\n'] and kills == []


def test_an_app_that_lost_its_decky_ends_itself(monkeypatch):
    parents = iter([7] + [1] * 20)
    _, kills = hang_up(True, 3.2, monkeypatch, lambda: next(parents))
    assert kills == [signal.SIGTERM]


def test_another_decky_is_left_alone(monkeypatch):
    monkeypatch.delitem(sys.modules, "decky_loader.localplatform.localsocket", raising=False)
    assert goodbye.patch() is False
