import logging
import os
import re
import secrets
import threading
import time
from datetime import date, datetime, timedelta
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from http.cookies import CookieError, SimpleCookie
from urllib.parse import parse_qs, urlsplit

from . import seom
from .content import PLACES, QUARTERS
from .ics import calendar
from .page import game, render, tally
from .schedule import TZ
from .store import Store

log = logging.getLogger("karlslund")
STATIC = {p.name: p.read_bytes() for p in (Path(__file__).parent / "static").iterdir() if p.is_file()}
TYPES = {".css": "text/css; charset=utf-8", ".js": "text/javascript; charset=utf-8", ".svg": "image/svg+xml", ".webp": "image/webp", ".png": "image/png", ".webmanifest": "application/manifest+json"}
CHECK, RETRY = 7 * 86400, 86400  # läs SEOM en gång i veckan, eller nästa dag om det misslyckades
STALE = timedelta(days=21)
NO_DATES = timedelta(days=30)  # så länge efter årets sista datum får nästa års lista dröja innan /health larmar


def refresh(store, fetch=seom.fetch):
    try:
        for tour in seom.parse(fetch()):
            seom.check_year(tour, store.tours())
            store.save_tour(tour, datetime.now(TZ))
            log.info("SEOM: %s datum för %s", len(tour["dates"]), tour["year"])
        return True
    except Exception as exc:  # behåll senast kända tider; /health larmar om det håller i sig
        log.warning("SEOM kunde inte läsas: %s", exc)
        return False


def refresh_loop(store):
    while True:
        time.sleep(CHECK if refresh(store) else RETRY)


def make_handler(store, started, clock=lambda: datetime.now(TZ)):
    class Handler(BaseHTTPRequestHandler):
        server_version, sys_version, timeout = "karlslund", "", 30

        def reply(self, code, body=b"", ctype="text/html; charset=utf-8", **headers):
            body = body.encode() if isinstance(body, str) else body
            self.send_response(code)
            base = {"Content-Type": ctype, "Content-Length": str(len(body)), "Cache-Control": "no-store",
                    "X-Content-Type-Options": "nosniff", "Referrer-Policy": "same-origin",
                    "Content-Security-Policy": "default-src 'none'; style-src 'self'; script-src 'self'; img-src 'self' data:; "
                                               "connect-src 'self'; manifest-src 'self'; form-action 'self'; base-uri 'none'; frame-ancestors 'none'"}
            for k, v in (base | {k.replace("_", "-"): v for k, v in headers.items()}).items():
                self.send_header(k, v)
            self.end_headers()
            if self.command != "HEAD":
                self.wfile.write(body)

        @staticmethod
        def valid(text):
            return int(text) if text.isascii() and text.isdigit() and int(text) in QUARTERS else None

        def page(self, notice="", quarter=False):
            if quarter is False:  # inget val i adressen: använd det som webbläsaren minns
                quarter = self.valid(self.cookie("kvarter"))
            return render(store, clock(), notice, quarter, self.voter())

        def cookie(self, name):
            try:
                found = SimpleCookie(self.headers.get("Cookie", "")).get(name)
            except CookieError:
                found = None
            return found.value if found else ""

        def voter(self):
            """Slumpat id så att samma webbläsare räknas en gång. Säger inget om vem det är."""
            value = self.cookie("rost")
            return value if re.fullmatch(r"[0-9a-f]{32}", value) else ""

        def do_GET(self):
            path = urlsplit(self.path).path
            if path == "/":
                chosen = parse_qs(urlsplit(self.path).query).get("kvarter")
                if chosen is None:
                    return self.reply(200, self.page())
                quarter = self.valid(chosen[0])
                return self.reply(200, self.page(quarter=quarter),
                                  Set_Cookie=f"kvarter={quarter or 0}; Max-Age=31536000; Path=/; SameSite=Lax; HttpOnly")
            if path == "/spel":
                return self.reply(200, game())
            if path == "/mobila-atervinningen.ics":
                return self.reply(200, calendar(store.tours(), clock()), "text/calendar; charset=utf-8")
            if path == "/health":
                last = max((d for t in store.tours() for d in t["dates"]), default="2000-01-01")
                problem = ""
                if clock() - (store.checked() or started) >= STALE:
                    problem = "SEOM har inte kunnat läsas på tre veckor"
                elif clock().date() - date.fromisoformat(last) > NO_DATES:
                    problem = "Nästa års datum för mobila återvinningen saknas"
                return self.reply(503 if problem else 200, problem or "ok", "text/plain; charset=utf-8")
            name = path.removeprefix("/static/")
            if path.startswith("/static/") and name in STATIC:
                return self.reply(200, STATIC[name], TYPES[Path(name).suffix], Cache_Control="public, max-age=300")
            self.reply(404, "Sidan finns inte.", "text/plain; charset=utf-8")

        do_HEAD = do_GET

        def do_POST(self):
            self.close_connection = True
            action, _, bin_id = urlsplit(self.path).path.strip("/").partition("/")
            if action not in ("fullt", "plats", "angra") or bin_id not in PLACES:
                return self.reply(404, "Sidan finns inte.", "text/plain; charset=utf-8")
            if self.headers.get("Sec-Fetch-Site", "same-origin") not in ("same-origin", "none"):
                return self.reply(403, "Otillåtet.", "text/plain; charset=utf-8")
            voter = self.voter() or secrets.token_hex(16)
            if action == "plats" and bin_id not in tally(store.votes(), voter, clock()):
                pass  # markeringen är redan borta, till exempel om sidan var gammal
            elif action != "angra":
                store.vote(bin_id, voter, action, clock())
            else:
                store.unvote(bin_id, voter)
            self.reply(303, Location=f"/#{PLACES[bin_id][1]}",
                       Set_Cookie=f"rost={voter}; Max-Age=2592000; Path=/; SameSite=Lax; HttpOnly")

        def log_message(self, *args):
            pass  # inga besöksloggar, inga IP-adresser

    return Handler


def main():
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(message)s")
    store = Store(Path(os.environ.get("DATA_DIR", "data")) / "karlslund.db")
    threading.Thread(target=refresh_loop, args=(store,), daemon=True).start()
    port = int(os.environ.get("PORT", "8097"))
    log.info("Lyssnar på port %s", port)
    ThreadingHTTPServer(("", port), make_handler(store, datetime.now(TZ))).serve_forever()


if __name__ == "__main__":
    main()
