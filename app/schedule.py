"""Tömningsdagar. Ren logik utan klocka eller databas, så att den går att testa."""
from datetime import date, datetime, time, timedelta
from zoneinfo import ZoneInfo

TZ = ZoneInfo("Europe/Stockholm")
# Uppgifter om fulla kärl tas bort kl. 07 på tömningsdagen. Dagen visas ändå som "i dag" till midnatt.
CLEAR_AT = time(7, 0)
DAYS = ["måndag", "tisdag", "onsdag", "torsdag", "fredag", "lördag", "söndag"]
MONTHS = ["januari", "februari", "mars", "april", "maj", "juni", "juli",
          "augusti", "september", "oktober", "november", "december"]


def is_pickup(rule, day):
    if rule["type"] == "odd_weeks":
        return day.weekday() == rule["weekday"] and day.isocalendar()[1] % 2 == 1
    if rule["type"] == "interval":
        return (day - rule["anchor"]).days % rule["days"] == 0
    raise ValueError(f"Okänd regel: {rule['type']}")


def next_pickups(rule, now, count=2):
    if rule is None:  # schemat är okänt: gissa aldrig
        return []
    day = now.astimezone(TZ).date()
    found = []
    while len(found) < count:
        if is_pickup(rule, day):
            found.append(day)
        day += timedelta(days=1)
    return found


def mark_is_active(rule, marked_at, now):
    """En uppgift gäller fram till kl. 07 nästa tömningsdag efter att den lämnades.
    Är datumet okänt gäller den i 14 dagar, eftersom kärlen töms varannan vecka."""
    return now < clears_at(rule, marked_at)


def clears_at(rule, marked_at):
    """När en uppgift som lämnades `marked_at` tas bort."""
    if rule is None:
        return marked_at + timedelta(days=14)
    clears = (datetime.combine(d, CLEAR_AT, TZ) for d in next_pickups(rule, marked_at, 2))
    return next(c for c in clears if c > marked_at)


def fmt_date(day, today=None):
    text = f"{DAYS[day.weekday()]} {day.day} {MONTHS[day.month - 1]}"
    return text if today is None or day.year == today.year else f"{text} {day.year}"


def relative(day, today):
    n = (day - today).days
    return {0: "i dag", 1: "i morgon"}.get(n, f"om {n} dagar")
