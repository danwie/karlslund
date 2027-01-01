import html
import json
import re
import tempfile
import threading
import unittest
import urllib.error
import urllib.parse
import urllib.request
from datetime import date, datetime, timedelta
from http.server import ThreadingHTTPServer
from pathlib import Path
from unittest import mock

from app import seom
from app.content import BIN_BY_ID, BINS, ITEMS, PLACES, home_quarter
from app.page import render
from app.content import ADDRESSES, QUARTERS, quarters_with
from app.schedule import TZ, mark_is_active, next_pickups, fmt_date
from app.server import make_handler, refresh
from app.store import Store


def at(y, m, d, h=12, mi=0):
    return datetime(y, m, d, h, mi, tzinfo=TZ)


PLAST, PAPPER = ({"type": "odd_weeks", "weekday": d} for d in (1, 4))
EVERY_14 = {"type": "interval", "anchor": date(2026, 12, 31), "days": 14}
PAGE = (Path(__file__).parent / "seom.html").read_text(encoding="utf-8")


class Schedule(unittest.TestCase):
    def test_week_53_is_followed_by_week_1(self):
        self.assertEqual(next_pickups(PLAST, at(2026, 12, 28), 3), [date(2026, 12, 29), date(2027, 1, 5), date(2027, 1, 19)])

    def test_pickup_day_is_shown_all_day(self):
        self.assertEqual(next_pickups(PAPPER, at(2027, 1, 1, 23, 59), 1), [date(2027, 1, 1)])
        self.assertEqual(next_pickups(PAPPER, at(2027, 1, 2, 0), 1), [date(2027, 1, 8)])

    def test_interval_rule(self):
        self.assertEqual(next_pickups(EVERY_14, at(2026, 12, 10), 3), [date(2026, 12, 17), date(2026, 12, 31), date(2027, 1, 14)])

    def test_mark_is_cleared_at_seven_on_pickup_day(self):
        marked = at(2027, 1, 2)
        self.assertTrue(mark_is_active(PLAST, marked, at(2027, 1, 5, 6, 59)))
        self.assertFalse(mark_is_active(PLAST, marked, at(2027, 1, 5, 7)))

    def test_mark_after_seven_lasts_to_next(self):
        self.assertTrue(mark_is_active(PLAST, at(2027, 1, 5, 7), at(2027, 1, 19, 6, 59)))
        self.assertFalse(mark_is_active(PLAST, at(2027, 1, 5, 7), at(2027, 1, 19, 7)))

    def test_unknown_schedule_is_never_guessed(self):
        self.assertEqual(next_pickups(None, at(2027, 1, 1)), [])
        self.assertTrue(mark_is_active(None, at(2027, 1, 1), at(2027, 1, 15, 11)))
        self.assertFalse(mark_is_active(None, at(2027, 1, 1), at(2027, 1, 15)))

    def test_summer_time(self):
        self.assertTrue(mark_is_active(PLAST, at(2027, 3, 27), at(2027, 3, 30, 6, 59)))
        self.assertFalse(mark_is_active(PLAST, at(2027, 3, 27), at(2027, 3, 30, 7)))


class Seom(unittest.TestCase):
    def test_real_page(self):
        self.assertEqual(seom.parse(PAGE), [seom.SEED])

    def test_next_year(self):
        teaser = PAGE.replace("Turlista mobila", "Turlista 2028 kommer i december</p><h2>Turlista mobila", 1)
        self.assertEqual(seom.parse(teaser), [seom.SEED])
        both = PAGE + PAGE.replace("2027", "2028").replace("14 januari", "13 januari")
        self.assertEqual([t["year"] for t in seom.parse(both)], [2027, 2028])

    def test_changed_heading_alone_is_not_a_new_year(self):
        tour = seom.parse(PAGE.replace("2027", "2028"))[0]
        with self.assertRaises(seom.ParseError):
            seom.check_year(tour, [seom.SEED])

    def test_rejects_broken_pages(self):
        for bad in ("", PAGE.replace("Rättviksvägen", "X"), PAGE.replace("2027", ""), PAGE.replace("14 januari", "99 januari")):
            with self.assertRaises(seom.ParseError):
                seom.parse(bad)


class Web(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.store = Store(Path(self.tmp.name) / "t.db")
        self.now = at(2027, 1, 2)
        srv = ThreadingHTTPServer(("127.0.0.1", 0), make_handler(self.store, self.now, lambda: self.now))
        threading.Thread(target=srv.serve_forever, args=(0.02,), daemon=True).start()
        self.addCleanup(srv.server_close)
        self.addCleanup(srv.shutdown)
        self.url = f"http://127.0.0.1:{srv.server_port}"

    def req(self, path, method="GET", **headers):
        try:
            with urllib.request.urlopen(urllib.request.Request(self.url + path, method=method, headers=headers)) as r:
                return r.status, r.read().decode()
        except urllib.error.HTTPError as err:
            with err:
                return err.code, err.read().decode()

    def vote(self, action, key, who):
        return self.req(f"/{action}/{key}", "POST", Cookie=f"rost={who * 32}; kvarter={key.split('-')[0]}")[1]

    def test_votes_are_counted_once_per_browser(self):
        self.vote("fullt", "3-plast", "a")
        self.assertIn("1 säger fullt", self.req("/", Cookie="kvarter=3")[1])
        self.vote("fullt", "3-plast", "a")
        self.assertIn("1 säger fullt", self.req("/", Cookie="kvarter=3")[1])
        self.vote("fullt", "3-plast", "b")
        page = self.req("/", Cookie=f"kvarter=3; rost={'b' * 32}")[1]
        self.assertIn("2 säger fullt", page)
        self.assertNotIn('action="/fullt/3-plast"', page)  # har redan tryckt
        self.assertIn('action="/angra/3-plast"', page)
        self.assertIn('action="/fullt/3-plast"', self.req("/", Cookie="kvarter=3")[1])  # en granne kan hålla med

    def test_undo_only_removes_own_vote(self):
        self.vote("fullt", "3-plast", "a")
        self.vote("fullt", "3-plast", "b")
        self.assertIn("2 säger fullt", self.vote("angra", "3-plast", "c"))  # har inte tryckt
        self.assertIn("1 säger fullt", self.vote("angra", "3-plast", "a"))
        self.assertNotIn("säger fullt", self.vote("angra", "3-plast", "b"))

    def test_two_neighbours_can_clear_a_full_bin(self):
        self.vote("fullt", "3-plast", "a")
        self.vote("fullt", "3-plast", "b")
        self.vote("plats", "3-plast", "c")
        page = self.vote("plats", "3-plast", "c")  # samma person räknas en gång
        self.assertIn("2 säger fullt", page)
        self.assertIn("1 granne till behöver markera ledigt", page)
        self.assertNotIn("säger fullt", self.vote("plats", "3-plast", "d"))
        self.assertEqual(self.store.votes(), {})

    def test_new_full_restarts_the_count(self):
        self.vote("fullt", "3-plast", "a")
        self.vote("plats", "3-plast", "c")
        self.vote("fullt", "3-plast", "b")
        self.assertIn("2 säger fullt", self.vote("plats", "3-plast", "d"))

    def test_space_is_only_offered_to_others_when_full(self):
        self.assertNotIn("/plats/", self.req("/", Cookie="kvarter=3")[1])
        self.vote("plats", "3-plast", "c")
        self.assertEqual(self.store.votes(), {})  # inget att säga emot
        self.assertNotIn('action="/plats/3-plast"', self.vote("fullt", "3-plast", "a"))
        self.assertIn('action="/plats/3-plast"', self.req("/", Cookie="kvarter=3")[1])

    def test_votes_expire(self):
        self.vote("fullt", "3-plast", "a")
        self.now = at(2027, 1, 16)
        self.assertNotIn("säger fullt", self.req("/")[1])
        self.assertIn("1 säger fullt", self.vote("fullt", "3-plast", "b"))

    def test_browser_gets_random_id_and_forged_id_is_ignored(self):
        self.req("/fullt/3-plast", "POST", Cookie="rost=<script>")
        (who, _, _), = self.store.votes()["3-plast"]
        self.assertRegex(who, r"^[0-9a-f]{32}$")

    def test_confirmed_date_is_shown_and_clears_votes(self):
        rule = {"type": "interval", "anchor": date(2027, 1, 12), "days": 14}
        with mock.patch.dict(BIN_BY_ID["plast"], rule=rule):
            self.assertIn("Töms </span>Tisdag 12 jan<", self.vote("fullt", "3-plast", "a"))
            self.now = at(2027, 1, 12, 7)
            page = self.req("/")[1]
            self.assertIn("Töms </span>I dag<", page)
            self.assertNotIn("säger fullt", page)

    def test_unconfirmed_dates_are_never_shown(self):
        page = self.req("/")[1]
        self.assertNotRegex(page, r"(?i)Töms (</span>)?(i dag|i morgon|om \d|\w+dag \d)")

    def test_full_only_counts_for_own_quarter(self):
        self.vote("fullt", "1-papper", "a")
        act = lambda q: self.req("/", Cookie=f"kvarter={q}")[1].split('id="act-papper"')[1].split("</div>")[0]
        self.assertIn("Fullt</p>", act(2))
        self.assertIn("Håller med", act(2))
        self.assertIn("Ledigt</p>", act(9))
        self.assertIn("Markera fullt", act(9))
        self.assertNotIn("<form", act(0))  # utan valt kvarter kan man inte markera allt på en gång
        self.assertIn('action="/fullt/9-papper"', self.req("/", Cookie="kvarter=0")[1])  # finns när raden öppnas

    def test_only_a_summary_without_chosen_quarter(self):
        part = lambda name, q, who="": self.req("/", Cookie=f"kvarter={q}; rost={who * 32}")[1].split(f'id="{name}-fargat-glas"')[1].split("</li>" if name == "note" else "</summary>")[0]
        act = lambda q: self.req("/", Cookie=f"kvarter={q}")[1].split('id="act-fargat-glas"')[1].split("</div>")[0]
        self.assertIn("Alla lediga</p>", act(0))
        self.vote("fullt", "5-fargat-glas", "a")
        for q in (0, 3):  # inget kvarter valt, eller ett kvarter utan eget kärl
            self.assertIn(f"1 av {len(quarters_with('fargat-glas'))} fulla</p>", act(q))
            self.assertNotIn("<form", act(q))
        self.assertNotIn("<form", part("note", 0))
        self.assertNotIn("säger fullt", part("note", 0))
        # Valt kvarter utan eget kärl: de kärl man kan gå till visas var för sig.
        self.assertIn('action="/plats/5-fargat-glas"', part("note", 3))
        self.assertIn('action="/angra/5-fargat-glas"', part("note", 3, "a"))

    def test_many_changes_are_allowed(self):
        for _ in range(20):
            self.assertIn("1 säger fullt", self.vote("fullt", "3-plast", "a"))
            self.assertNotIn("säger fullt", self.vote("angra", "3-plast", "a"))

    def test_can_be_installed_as_app(self):
        manifest = json.loads(self.req("/static/app.webmanifest")[1])
        self.assertEqual((manifest["start_url"], manifest["display"]), ("/", "standalone"))
        for src in {i["src"] for i in manifest["icons"]} | {"/static/app-180.png"}:
            with urllib.request.urlopen(self.url + src) as r:
                self.assertEqual(r.headers["Content-Type"], "image/png")
                head = r.read(24)
                size = int(re.search(r"-(\d+)", src)[1])
                self.assertEqual((int.from_bytes(head[16:20]), int.from_bytes(head[20:24])), (size, size))

    def test_every_quarter_has_address_and_map_square(self):
        page = self.req("/", Cookie="kvarter=3")[1]
        self.assertEqual(sorted(q for n in ADDRESSES.values() for q in n), sorted(QUARTERS))
        self.assertIn('<option value="3" selected>Kvarter 3, nr 41–59</option>', page)
        for q in QUARTERS:
            self.assertIn(f'href="/?kvarter={q}"', page)
        self.assertEqual(page.count('aria-current="true"'), 1)

    def test_addresses_do_not_overlap(self):
        seen = {}
        for street, numbers in ADDRESSES.items():
            for q, nr in numbers.items():
                a, b = map(int, nr.split("–"))
                self.assertEqual({a % 2, b % 2}, {1 if "udda" in street else 0})
                for n in range(a, b + 1, 2):
                    self.assertNotIn((street.split(",")[0], n), seen)
                    seen[street.split(",")[0], n] = q

    def test_full_bin_links_to_what_to_do(self):
        link = 'href="#fullt">Fullt? Så gör du</a>'
        def get(part, q, who=""):
            page = self.req("/", Cookie=f"kvarter={q}; rost={who * 32}")[1]
            self.assertIn('<details id="fullt">', page)
            return page.split(f'id="{part}-fargat-glas"')[1].split("</li>\n" if part == "note" else '<p class="tip">')[0]
        self.assertNotIn(link, get("note", 5))
        self.assertNotIn(link, get("status", 0))
        self.vote("fullt", "5-fargat-glas", "a")
        for q, who in ((5, ""), (5, "a"), (3, ""), (3, "a")):
            self.assertEqual(get("note", q, who).split('class="accordion')[0].count(link), 1)
        self.assertIn(link, get("status", 0))
        self.vote("plats", "5-fargat-glas", "b")
        self.assertIn(link, get("note", 5, "b"))

    def test_notice_until_every_bin_has_a_schedule(self):
        from unittest.mock import patch
        from app import page as p
        self.assertIn("Sidan är inte helt klar", self.req("/")[1])
        with patch.object(p, "BINS", [{**b, "rule": {"type": "odd_weeks", "weekday": 1}} for b in p.BINS]):
            self.assertNotIn("Sidan är inte helt klar", self.req("/")[1])

    def test_says_who_empties_the_bins(self):
        page = self.req("/")[1]
        self.assertIn("Kärlen töms av <strong>Verdis</strong>", page)
        self.assertIn("Töms varannan tisdag av Verdis.", page)

    def test_other_quarters_show_free_or_full(self):
        self.vote("fullt", "9-metall", "a")
        page = self.req("/", Cookie="kvarter=1")[1].split('id="status-metall"')[1].split('<p class="tip">')[0]
        rows = {int(re.search(r"Kvarter (\d+)", li)[1]): li for li in page.split("<li>")[1:]}
        self.assertEqual(set(rows), {9, 10})
        self.assertIn("Fullt</p>", rows[9])
        self.assertIn("1 säger fullt", rows[9])
        self.assertIn("Ledigt</p>", rows[10])

    def test_asks_before_saving_and_says_how_many_are_left(self):
        def button(action, page):
            return html.unescape(re.search(rf'action="/{action}/3-plast"><button([^>]*)>', page)[1])
        get = lambda who: self.req("/", Cookie=f"kvarter=3; rost={who * 32}")[1]
        self.assertIn("Alla grannar ser då att kärlet är fullt", button("fullt", get("a")))
        self.vote("fullt", "3-plast", "a")
        self.assertNotIn("data-ask", button("angra", get("a")))
        self.assertIn("1 granne till måste också markera ledigt", button("plats", get("b")))
        self.assertNotIn("säger ledigt", get("b"))
        self.vote("plats", "3-plast", "b")
        self.assertIn("1 av 2 säger ledigt", get("c"))
        self.assertIn("den sista som behövs", button("plats", get("c")))
        self.vote("plats", "3-plast", "c")
        self.assertNotIn("säger fullt", get("c"))

    def test_possible_days_are_shown_until_the_first_has_passed(self):
        row = lambda name: self.req("/")[1].split(f'id="row-{name}"')[1].split("</summary>")[0]
        self.now = at(2027, 1, 5, 20)
        self.assertIn("Töms 5 eller 12 jan<", row("plast"))
        self.assertIn("Töms 6 eller 13 jan<", row("fargat-glas"))
        self.assertNotIn(" eller ", row("papper"))
        self.now = at(2027, 1, 6, 0)
        self.assertNotIn(" eller ", row("plast"))
        self.assertIn("Töms 6 eller 13 jan<", row("fargat-glas"))
        with mock.patch.dict(BIN_BY_ID["fargat-glas"], rule={"type": "odd_weeks", "weekday": 2}):
            self.assertNotIn(" eller ", row("fargat-glas"))

    def test_show_button_only_exists_without_javascript(self):
        self.assertRegex(self.req("/")[1], r"<noscript><button[^>]*>Visa</button></noscript>")

    def test_ids_are_unique(self):
        self.vote("fullt", "5-fargat-glas", "a")
        for q in range(11):
            ids = re.findall(r' id="([^"]+)"', self.req("/", Cookie=f"kvarter={q}")[1])
            self.assertEqual(len(ids), len(set(ids)))

    def test_button_is_visible_without_opening_anything(self):
        act = self.req("/", Cookie="kvarter=1")[1].split('id="act-papper"')[1].split("</div>")[0]
        self.assertIn('action="/fullt/1-papper"', act)
        self.assertNotIn("<details", act)

    def test_alternatives_are_listed_when_full(self):
        self.vote("fullt", "1-papper", "a")
        self.vote("fullt", "3-papper", "a")
        self.assertIn("Ingen har sagt att det är fullt i kvarter 4, 6, 7 och 9", self.req("/", Cookie="kvarter=2")[1])

    def test_all_bins_can_be_marked_from_any_quarter(self):
        for q in range(11):
            page = self.req("/", Cookie=f"kvarter={q}")[1]
            for key in PLACES:
                self.assertEqual(page.count(f'action="/fullt/{key}"'), 1, (q, key))

    def test_quarter_choice_is_remembered_and_validated(self):
        with urllib.request.urlopen(self.url + "/?kvarter=9") as r:
            self.assertIn("kvarter=9", r.headers["Set-Cookie"])
            self.assertIn('value="9" selected', r.read().decode())
        for bad in ("11", "-1", "x", "%3Cscript%3E", "²"):
            self.assertEqual(self.req("/?kvarter=" + urllib.parse.quote(bad, safe="%"))[0], 200)

    def test_places_match_the_letter(self):
        self.assertEqual(len(PLACES), 21)
        self.assertEqual([home_quarter("papper", q) for q in range(1, 11)], [1, 1, 3, 4, 6, 6, 7, 7, 9, 6])
        self.assertEqual([home_quarter("metall", q) for q in range(1, 11)], [2, 2, None, None, 10, 10, None, None, 9, 10])
        self.assertEqual([home_quarter("fargat-glas", q) for q in range(1, 11)], [2, 2, None, None, 5, 5, None, None, 9, 5])

    def test_rejects(self):
        self.assertEqual(self.req("/fullt/okand", "POST")[0], 404)
        self.assertEqual(self.req("/static/../server.py")[0], 404)
        self.assertEqual(self.req("/fullt/3-plast", "POST", **{"Sec-Fetch-Site": "cross-site"})[0], 403)
        self.assertEqual(self.store.votes(), {})

    def test_calendar(self):
        code, body = self.req("/mobila-atervinningen.ics")
        self.assertEqual((code, body.count("BEGIN:VEVENT")), (200, 11))
        self.assertIn("DTSTART:20270114T153000Z\r\nDTEND:20270114T183000Z", body)  # vintertid
        self.assertIn("DTSTART:20270610T143000Z\r\nDTEND:20270610T173000Z", body)  # sommartid
        self.assertTrue(all(len(x.encode()) <= 75 for x in body.split("\r\n")))
        text = body.replace("\r\n ", "")
        self.assertIn("LOCATION:Rättviksvägen 5\\, Sollentuna", text)
        self.assertNotIn("karlslund", text.lower())  # används även av andra än boende

    def test_calendar_help_points_to_existing_file(self):
        page = self.req("/")[1]
        self.assertIn('href="webcal://www.wieselberg.se/mobila-atervinningen.ics"', page)
        self.assertEqual(self.req("/mobila-atervinningen.ics")[0], 200)

    def test_health_goes_bad(self):
        self.assertEqual(self.req("/health")[0], 200)
        self.now += timedelta(days=20)
        self.assertEqual(self.req("/health")[0], 200)
        self.now += timedelta(days=2)
        self.assertEqual(self.req("/health")[0], 503)

    def test_health_warns_when_next_year_is_missing(self):
        for day, code in ((at(2028, 1, 8), 200), (at(2028, 1, 9), 503)):
            self.now = day
            self.store.save_tour(seom.SEED, day)
            self.assertEqual(self.req("/health")[0], code)

    def test_failed_refresh_keeps_dates(self):
        self.assertFalse(refresh(self.store, lambda: "trasig"))
        self.assertEqual(self.store.tours(), [seom.SEED])

    def test_next_year_keeps_december(self):
        self.store.save_tour({**seom.SEED, "year": 2028, "dates": ["2028-01-13"]}, self.now)
        page = render(self.store, at(2027, 12, 1))
        self.assertIn("Torsdag 9 december", page)
        self.assertIn("Torsdag 13 januari 2028", page)

    def test_no_dates_left(self):
        self.assertIn("inte publicerade än", render(self.store, at(2027, 12, 9, 20)))

    def test_symbols_are_served(self):
        for b in BINS:
            with urllib.request.urlopen(f"{self.url}/static/symbol-{b['id']}.webp") as r:
                self.assertEqual(r.headers["Content-Type"], "image/webp")

    def test_voter_is_told_when_the_mark_goes_away(self):
        page = self.vote("fullt", "3-plast", "a")
        self.assertIn("Din markering tas bort automatiskt efter nästa tömning, senast " + fmt_date((self.now + timedelta(days=14)).date()), page)
        self.assertNotIn("Din markering", self.req("/", Cookie="kvarter=3")[1])
        self.assertNotIn("Din markering", self.vote("angra", "3-plast", "a"))
        with mock.patch.dict(BIN_BY_ID["plast"], rule={"type": "interval", "anchor": date(2027, 1, 12), "days": 14}):
            self.assertIn("på tömningsdagen, tisdag 12 januari.", self.vote("fullt", "3-plast", "a"))

    def test_confirmed_date_comes_before_the_usual_day(self):
        with mock.patch.dict(BIN_BY_ID["plast"], rule={"type": "interval", "anchor": date(2027, 1, 12), "days": 14}):
            row = self.req("/", Cookie="kvarter=3")[1].split('id="row-plast"')[1]
            self.assertLess(row.index("Tisdag 12 jan"), row.index("Varannan tisdag"))

    def test_milk_carton_cap_advice(self):
        self.assertIn("Plastkorken på mjölk och juice får sitta kvar.", self.req("/")[1])

    def test_game_uses_the_same_facts(self):
        code, page = self.req("/spel")
        self.assertEqual(code, 200)
        data = json.loads(html.unescape(page.split('data-questions="')[1].split('"')[0]))
        self.assertEqual([(q["item"], q["to"], q["bin"]) for q in data], [(n, to, b) for n, to, b, _ in ITEMS])
        self.assertEqual({q["bin"] for q in data if q["bin"]}, set(BIN_BY_ID))

    def test_game_always_offers_the_right_answer(self):
        page = self.req("/spel")[1]
        data = {q["item"]: q["ok"] for q in json.loads(html.unescape(page.split('data-questions="')[1].split('"')[0]))}
        buttons = set(re.findall(r'data-bin="([^"]+)"', page))
        self.assertEqual({key for ok in data.values() for key in ok}, buttons)
        self.assertEqual(data["Matrester"], ["mat"])
        self.assertEqual(data["Blöja"], ["rest"])
        self.assertEqual(data["Diskborste"], ["rest", "annat"])
        self.assertEqual(data["Porslin och keramik"], ["annat"])

    def test_header_shows_next_mobile_date(self):
        self.assertIn("Mobil återvinning tors 14 jan, <span class=\"nowrap\">16.30–19.30</span>", self.req("/")[1])

    def test_items_point_to_real_bins(self):
        for name, to, bid, _ in ITEMS:
            if bid:
                self.assertEqual(to, BIN_BY_ID[bid]["name"], name)
        self.assertEqual(len(BINS), 5)


if __name__ == "__main__":
    unittest.main()
