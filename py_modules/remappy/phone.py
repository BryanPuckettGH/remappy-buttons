"""A tiny web page on the home network, for a phone that takes a report from this handheld. See
pages.py for what the phone shows.

It is open only while the window with the QR code is. The address holds a random key, nothing
can be sent to it, and it closes by itself.
"""

import asyncio
import secrets
import socket

from . import hw, phrases

OPEN_S = 600
PORTS = range(8490, 8500)          # Glowy has the ten before these
FIREWALL = "firewall-cmd"


def my_address():
    """The address other devices at home can reach. Nothing is sent by this."""
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
        try:
            s.connect(("192.0.2.1", 9))      # an address that exists nowhere
            address = s.getsockname()[0]
        except OSError:
            return None
    return None if address.startswith("127.") else address


class Phone:
    def __init__(self, log=None, address=my_address):
        self.address, self.log = address, log or (lambda msg: None)
        self.server = self.timer = self.page = None
        self.key = self.url = None

    async def open(self, page):
        """Returns the address for the QR code, or None without a network. `page(language)` makes
        what the phone shows."""
        await self.close()
        self.page = page
        host = self.address()
        if not host:
            return None
        self.key = secrets.token_urlsafe(9)
        for port in PORTS:
            try:
                self.server = await asyncio.start_server(self._serve, host, port, limit=16384)
                break
            except OSError as e:
                self.log(f"phone page: {e}")
        if not self.server:
            return None
        await asyncio.to_thread(self._let_in, port)
        self.url = f"http://{host}:{port}/{self.key}/"
        self.timer = asyncio.get_running_loop().call_later(OPEN_S, lambda: asyncio.ensure_future(self.close()))
        return self.url

    @staticmethod
    def _let_in(port):
        """A firewall that runs gets a gap for ten minutes. It closes by itself."""
        if hw.run(FIREWALL, "--state"):
            hw.run(FIREWALL, f"--add-port={port}/tcp", f"--timeout={OPEN_S}")

    async def close(self):
        if self.timer:
            self.timer.cancel()
        if self.server:
            self.server.close()
        self.server = self.timer = self.page = self.key = self.url = None

    async def _serve(self, r, w):
        try:
            head = (await asyncio.wait_for(r.readuntil(b"\r\n\r\n"), 15)).decode("latin-1").split("\r\n")
            method, path = (head[0].split(" ") + ["", ""])[:2]
            headers = {k.strip().lower(): v.strip() for k, _, v in (h.partition(":") for h in head[1:])}
            start = f"/{self.key}/"
            if self.key and secrets.compare_digest(path.encode(), start.encode()) and method == "GET":
                await self._answer(w, 200, self.page(phrases.pick(headers.get("accept-language"))), "text/html")
            else:
                await self._answer(w, 404, "closed")
        except (OSError, ValueError, asyncio.IncompleteReadError, asyncio.LimitOverrunError, asyncio.TimeoutError):
            pass
        finally:
            w.close()

    @staticmethod
    async def _answer(w, code, text, kind="text/plain"):
        body = text.encode()
        w.write(f"HTTP/1.1 {code} OK\r\nContent-Type: {kind}; charset=utf-8\r\nContent-Length: {len(body)}\r\n"
                "Cache-Control: no-store\r\nReferrer-Policy: no-referrer\r\nX-Content-Type-Options: nosniff\r\n"
                "Connection: close\r\n\r\n".encode() + body)
        await w.drain()
