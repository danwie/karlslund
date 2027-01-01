"""Kalenderfil för mobila återvinningen, att prenumerera på i mobilen eller datorn."""
from datetime import date, datetime, time, timezone

from .content import LINKS
from .schedule import TZ


def _escape(s):
    return s.replace("\\", "\\\\").replace(";", "\\;").replace(",", "\\,").replace("\n", "\\n")


def _fold(line):
    """Rader får vara högst 75 byte (RFC 5545) och får inte delas mitt i ett å, ä eller ö."""
    out, size = "", 0
    for ch in line:
        n = len(ch.encode())
        if size + n > 75:
            out, size = out + "\r\n ", 1
        out, size = out + ch, size + n
    return out


def _utc(day, clock):
    return datetime.combine(day, time.fromisoformat(clock), TZ).astimezone(timezone.utc).strftime("%Y%m%dT%H%M%SZ")


# Kalendern används även av andra än boende i Karlslund. Nämn därför varken föreningen eller sidan här.
INFO = """Det här kan du lämna i mindre mängder: återbruk, elavfall (högst ungefär som en mikrovågsugn), mindre grovavfall, wellpapp, farligt avfall, ljuskällor, batterier, trädgårdsavfall och textilier.

Förpackningar tas inte emot, förutom wellpapp.

Kontrollera gärna tiden hos SEOM: """ + LINKS["seom"]


def calendar(tours, now):
    stamp = now.astimezone(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    lines = ["BEGIN:VCALENDAR", "VERSION:2.0", "PRODID:-//wieselberg.se//Mobila atervinningscentralen//SV",
             "CALSCALE:GREGORIAN", "METHOD:PUBLISH", "X-WR-CALNAME:Mobila återvinningscentralen",
             "X-WR-TIMEZONE:Europe/Stockholm", "X-WR-CALDESC:" + _escape("Norrviken, Rättviksvägen, nära nr 5"),
             "REFRESH-INTERVAL;VALUE=DURATION:P1D", "X-PUBLISHED-TTL:P1D"]
    for t in tours:
        for iso in t["dates"]:
            day = date.fromisoformat(iso)
            lines += ["BEGIN:VEVENT", f"UID:mobila-atervinningen-{iso}@wieselberg.se", f"DTSTAMP:{stamp}",
                      f"DTSTART:{_utc(day, t['start'])}", f"DTEND:{_utc(day, t['end'])}",
                      "SUMMARY:Mobila återvinningscentralen",
                      "LOCATION:" + _escape(t["place"].removeprefix("Nära ") + ", Sollentuna"),
                      "DESCRIPTION:" + _escape(INFO), "URL:" + LINKS["seom"], "STATUS:CONFIRMED", "END:VEVENT"]
    return "\r\n".join(map(_fold, lines + ["END:VCALENDAR"])) + "\r\n"
