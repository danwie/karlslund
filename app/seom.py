"""Hämtar SEOM:s turlista för mobila återvinningscentralen vid Rättviksvägen."""
import html
import re
import urllib.request
from datetime import date

from .content import LINKS
from .schedule import MONTHS


class ParseError(Exception):
    pass


def fetch():
    req = urllib.request.Request(LINKS["seom"], headers={"User-Agent": "Mozilla/5.0 (compatible; turlista/1.0)"})
    with urllib.request.urlopen(req, timeout=30) as r:
        return r.read(5_000_000).decode("utf-8")


def parse(page):
    """Returnerar en lista med {year, place, start, end, dates}, en per årslista på sidan.
    Är något oväntat kastas ParseError så att de senast kända tiderna behålls."""
    text = re.sub(r"(?s)<(script|style)\b.*?</\1>", "", page)
    text = re.sub(r"<(?:br|/p|/li|/h\d|/div|/span|/button)[^>]*>", "\n", text)
    text = html.unescape(re.sub(r"<[^>]+>", "", text)).replace("\xa0", " ")
    heads = list(re.finditer(r"Turlista[^\n]{0,60}?(20\d\d)", text))
    if not heads:
        raise ParseError("hittar inget årtal för turlistan")
    found, error = [], None
    # Varje lista läses för sig, så att ett omnämnande av nästa år inte ger fel år på årets datum.
    for head, end in zip(heads, [h.start() for h in heads[1:]] + [len(text)]):
        try:
            found.append(_parse_year(int(head[1]), text[head.end():end]))
        except ParseError as e:
            error = e
    if not found:
        raise error
    return found


def check_year(tour, known):
    """Byts bara rubrikens årtal ut är datumen fortfarande förra årets. Spara dem inte som nya."""
    days = {d[5:] for d in tour["dates"]}
    for old in known:
        if old["year"] != tour["year"] and days <= {d[5:] for d in old["dates"]}:
            raise ParseError(f"datumen för {tour['year']} är desamma som för {old['year']}")


def _parse_year(year, text):
    block = re.search(r"Plats:\s*([^\n]*Rättviksvägen[^\n]*)(.*?)(?=Plats:|\Z)", text, re.S)
    if not block:
        raise ParseError("hittar inte Rättviksvägen")
    hours = re.search(r"Tid:\s*(\d{1,2})(?:[.:](\d\d))?\s*[–-]\s*(\d{1,2})(?:[.:](\d\d))?", block[2])
    if not hours:
        raise ParseError("hittar inga klockslag")
    h1, m1, h2, m2 = hours.groups()
    dates = set()
    for d, m in re.findall(rf"^\s*(\d{{1,2}}) ({'|'.join(MONTHS)})\s*$", block[2], re.M):
        try:
            dates.add(date(year, MONTHS.index(m) + 1, int(d)))
        except ValueError as e:
            raise ParseError(f"ogiltigt datum {d} {m}") from e
    if not 4 <= len(dates) <= 30:
        raise ParseError(f"orimligt antal datum: {len(dates)}")
    return {"year": year, "place": block[1].strip(),
            "start": f"{int(h1):02}:{m1 or '00'}", "end": f"{int(h2):02}:{m2 or '00'}",
            "dates": [d.isoformat() for d in sorted(dates)]}


# Inbyggd reserv så att sidan har rätt tider även om SEOM inte svarar första gången.
SEED = {"year": 2027, "place": "Nära Rättviksvägen 5", "start": "16:30", "end": "19:30",
        "dates": ["2027-01-14", "2027-02-11", "2027-03-11", "2027-04-15", "2027-06-10", "2027-07-15",
                  "2027-08-12", "2027-09-09", "2027-10-14", "2027-11-11", "2027-12-09"]}
