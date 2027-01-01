"""Bygger HTML-sidan. Allt fungerar utan JavaScript; app.js gör den bara smidigare."""
import json
from datetime import date, datetime, time
from hashlib import sha256
from html import escape as e
from pathlib import Path

from .content import ADDRESSES, COLLECTOR, BINS, ITEMS, LINKS, PLACES, QUARTERS, home_quarter, quarters_with
from .scene import SCENE
from .lucide import lucide
from .store import NEEDED
from .schedule import DAYS, MONTHS, TZ, clears_at, fmt_date, mark_is_active, next_pickups, relative

ICS = "www.wieselberg.se/mobila-atervinningen.ics"  # neutral adress, används även av andra än boende

# Ny adress när en fil ändras, så att ingen ser en gammal stilmall ur cachen.
VERSION = sha256(b"".join((Path(__file__).parent / "static" / n).read_bytes() for n in ("style.css", "app.js", "game.js"))).hexdigest()[:10]

def cap(s):
    return s[:1].upper() + s[1:]


def icon(bin_id):
    """Avfall Sveriges gemensamma symboler, samma som på kärlens dekaler. Ikon och färg får inte ändras."""
    return f'<img class="icon" src="/static/symbol-{bin_id}.webp" width="160" height="160" alt="">'


def join(names):
    return names[0] if len(names) == 1 else ", ".join(names[:-1]) + " och " + names[-1]


def next_mobile(tours, now):
    """Kort rad i sidhuvudet. Skärmläsare får datumet utskrivet."""
    up = upcoming_tours(tours, now)
    if not up:
        return ""
    d, t = up[0]
    short = f"{DAYS[d.weekday()][:4 if d.weekday() == 3 else 3]} {d.day} {MONTHS[d.month - 1][:3]}"
    clock = hours(t).removeprefix("kl. ")
    return f'''<a href="#mobila"><span aria-hidden="true">Mobil återvinning {short}, <span class="nowrap">{clock}</span></span><span class="vh">Mobila återvinningen kommer {e(fmt_date(d, now.date()))} {hours(t)}</span></a>'''


def tally(votes, voter, now):
    """{kärl: {count, latest, clears, plats}} för kärl som någon har markerat som fulla.
    clears = när den egna markeringen tas bort, plats = om man själv har sagt att det finns plats."""
    out = {}
    for key, rows in votes.items():
        if key not in PLACES:
            continue
        rule = next(b["rule"] for b in BINS if b["id"] == PLACES[key][1])
        rows = [r for r in rows if mark_is_active(rule, r[2], now)]
        full = [r for r in rows if r[1] == "fullt"]
        if full:
            out[key] = {"count": len(full), "latest": max(r[2] for r in full),
                        "clears": next((clears_at(rule, r[2]) for r in full if r[0] == voter), None),
                        "plats": any(r[0] == voter for r in rows if r[1] == "plats"),
                        "left": NEEDED - sum(r[1] == "plats" for r in rows)}
    return out


def is_full(b, q, marks):
    return f"{q}-{b['id']}" in marks


def qlist(qs):
    return "kvarter " + join([str(q) for q in qs])


def row(b, marks, now, quarter):
    """Det som syns om ett kärl innan man trycker på det. Ett bekräftat datum visas störst."""
    nxt = next_pickups(b["rule"], now, 1)
    home, qs = home_quarter(b["id"], quarter), quarters_with(b["id"])
    where = f'<span class="where">{cap(qlist([home] if home else qs))}</span>' if quarter else ""
    usual = e(cap(b["usual"]))
    if not nxt:
        days = maybe(b, now.date())
        if days:
            return f'<span class="maybe">Töms {days}</span><span class="usual">{usual}</span>{where}'
        return f'<span class="day">Töms {e(b["usual"])}{" · " + where if where else ""}</span>'
    return f'<span class="date"><span class="vh">Töms </span>{e(cap(short_date(nxt[0], now.date())))}</span><span class="usual">{usual}</span>{where}'


def maybe(b, today):
    """"5 eller 12 jan" medan schemat är obekräftat. När den första dagen har passerat vet vi inte längre, och då visas inget."""
    days = b.get("maybe")
    if b["rule"] or not days or today > days[0]:
        return ""
    first = f"{days[0].day}" if days[0].month == days[1].month else f"{days[0].day} {MONTHS[days[0].month - 1][:3]}"
    return f"{first} eller {days[1].day} {MONTHS[days[1].month - 1][:3]}"


def short_date(d, today):
    near = {0: "i dag", 1: "i morgon"}.get((d - today).days)
    return near or f"{DAYS[d.weekday()]} {d.day} {MONTHS[d.month - 1][:3]}"


def people(n):
    return "1 granne" if n == 1 else f"{n} grannar"


def question(action, name, left):
    """Frågan man får innan en markering sparas: (rubrik, text, ja-knapp). left = hur många som måste markera ledigt."""
    if action == "fullt":
        return (f"Markera {name} som fullt?", "Alla grannar ser då att kärlet är fullt. Ingen ser vem som har markerat, och du kan ångra dig.", "Ja, markera fullt")
    if left <= 1:
        text = "Din markering är den sista som behövs. Kärlet visas då som ledigt för alla grannar."
    else:
        text = f"Alla grannar kan se din markering. {cap(people(left - 1))} till måste också markera ledigt innan kärlet visas som ledigt."
    return (f"Markera {name} som ledigt?", text, "Ja, markera ledigt")


def form(action, key, label, name, variant="outline", suffix="", left=NEEDED):
    """Knapp som skickar en uppgift om ett bestämt kärl. Skärmläsare får höra vilket."""
    prefix = "plats" if action == "plats" else "btn"
    ask = "" if action == "angra" else "".join(f' data-{k}="{e(v)}"' for k, v in zip(("ask", "text", "yes"), question(action, name, left)))
    return f"""<form method="post" action="/{action}/{key}"><button class="btn" data-variant="{variant}" data-size="sm" id="{prefix}-{key}{suffix}" type="submit" data-name="{e(name)}"{ask}>{label}<span class="vh">: {e(name)}</span></button></form>"""


TIPS = '<a class="tips" href="#fullt">Fullt? Så gör du</a>'


def count_text(mark):
    return f'<span class="count">{mark["count"]} säger fullt</span>'


def space_ui(b, q, marks, tips=""):
    """Raden under ett fullt kärl: hur många som har markerat, och knappen för den som ser att det är ledigt."""
    key = f"{q}-{b['id']}"
    mark = marks.get(key)
    if not mark:
        return ""
    if mark["clears"]:
        return f'<p class="said">{count_text(mark)}. Tack! {cleared(b, mark)} {tips}</p>'
    if mark["plats"]:
        return f'<p class="said">{count_text(mark)}. {waiting(mark)} {tips}</p>'
    return f'<div class="space"><span>{count_text(mark)}{free_text(mark)} {tips}</span>{form("plats", key, "Markera ledigt", f"{b['name']} i kvarter {q}", left=mark["left"])}</div>'


def waiting(mark):
    return f"Tack! {cap(people(mark['left']))} till behöver markera ledigt innan kärlet visas som ledigt."


def free_text(mark):
    """Syns när någon har markerat ledigt men det inte räcker än."""
    said = NEEDED - mark["left"]
    return f'<span class="freed">{said} av {NEEDED} säger ledigt</span>' if said else ""


def cleared(b, mark):
    day = fmt_date(mark["clears"].astimezone(TZ).date())
    when = f"på tömningsdagen, {day}" if b["rule"] else f"efter nästa tömning, senast {day}"
    return f"Din markering tas bort automatiskt {when}."


def note(b, marks, quarter):
    """Remsan under ett kärl som är markerat som fullt. Utan eget kärl får varje fullt kärl en rad."""
    home = home_quarter(b["id"], quarter)
    if home:
        return space_ui(b, home, marks, TIPS)
    if not quarter:
        return ""
    out = ""
    for q in quarters_with(b["id"]):
        key, name = f"{q}-{b['id']}", f"{b['name']} i kvarter {q}"
        mark = marks.get(key)
        if not mark:
            continue
        button = form("angra", key, "Ångra", name, "secondary", "-rad") if mark["clears"] else \
            "" if mark["plats"] else form("plats", key, "Markera ledigt", name, suffix="-rad", left=mark["left"])
        more = cleared(b, mark) if mark["clears"] else waiting(mark) if mark["plats"] else ""
        out += f'<div class="space"><span><strong>Kvarter {q}:</strong> <span class="count">{mark["count"]} säger fullt</span>{"" if mark["plats"] else free_text(mark)}</span>{button}</div>' + \
            (f'<p class="said">{more}</p>' if more else "")
    return out + (f'<p class="said">{TIPS}</p>' if out else "")


def mark_text(at, now):
    days = (now.date() - at.date()).days
    day = {0: "i dag", 1: "i går"}.get(days, fmt_date(at.date()))
    return f"{day} kl. {at:%H.%M}"


def state(full, text=""):
    """Ledigt eller fullt. Det är det viktigaste på raden och syns därför före knappen."""
    return f'<p class="state {"full" if full else "free"}">{lucide("circle-alert" if full else "circle-check")}{text or ("Fullt" if full else "Ledigt")}</p>'


def vote_ui(b, q, marks):
    """Status och en mindre knapp. Den som har tryckt kan ångra sig, men ingen annans röst."""
    key, name = f"{q}-{b['id']}", f"{b['name']} i kvarter {q}"
    mark = marks.get(key)
    button = form("angra", key, "Ångra", name, "secondary") if mark and mark["clears"] else form("fullt", key, "Håller med" if mark else "Markera fullt", name)
    return state(bool(mark)) + button


def place(b, q, marks, home):
    return f"""<li><p class="pname"><strong>Kvarter {q}</strong>{" (ditt kärl)" if home == q else ""}</p><div class="vote">{vote_ui(b, q, marks)}</div>{space_ui(b, q, marks)}</li>"""


def places(b, numbers, marks, home):
    return '<ul class="places">' + "".join(place(b, q, marks, home) for q in numbers) + "</ul>"


def actions(b, marks, quarter):
    """Till höger på raden: status och knapp för det egna kärlet, annars en sammanfattning av alla."""
    home, qs = home_quarter(b["id"], quarter), quarters_with(b["id"])
    if home:
        return vote_ui(b, home, marks)
    full = sum(is_full(b, q, marks) for q in qs)
    return state(full, f"{full} av {len(qs)} fulla" if full else "Alla lediga")


def status(b, marks, now, quarter):
    home, qs = home_quarter(b["id"], quarter), quarters_with(b["id"])
    out = ""
    if home and is_full(b, home, marks):
        latest = marks[f"{home}-{b['id']}"]["latest"].astimezone(TZ)
        free = [q for q in qs if q != home and not is_full(b, q, marks)]
        other = f" Ingen har sagt att det är fullt i {qlist(free)}. Du får använda kärlen där." if free else ""
        out += f'<p>Fullt enligt uppgift {e(mark_text(latest, now))}.{other} <a href="#fullt">Fler tips</a></p>'
    if b["rule"]:
        nxt, after = next_pickups(b["rule"], now, 2)
        out += f"<p>Töms {relative(nxt, now.date())} av {COLLECTOR}. Därefter {e(fmt_date(after, now.date()))}.</p>"
    else:
        days = maybe(b, now.date())
        unsure = f"Nästa tömning är troligen {days}. Vi väntar på besked om vilken dag som gäller." if days else "Vi har inget bekräftat datum för nästa tömning."
        out += f"<p>Töms {b['usual']} av {COLLECTOR}. {unsure}</p>"
    if quarter and not home:
        out += "<p>Ditt kvarter har inget eget kärl för det här. Gå till det närmaste.</p>"
    if not home:
        tips = f"<p>{TIPS}</p>" if any(is_full(b, q, marks) for q in qs) else ""
        return places(b, qs, marks, home) + tips + out
    others = places(b, [q for q in qs if q != home], marks, home)
    return out + f'<details class="others"><summary>Kärl i andra kvarter{lucide("chevron-down")}</summary>{others}</details>'


def card(b, marks, now, quarter):
    yes = "".join(f"<li>{e(x)}</li>" for x in b["yes"])
    no = "".join(f"<li>{e(x)}<span class=\"to\">{e(to)}</span></li>" for x, to in b["no"])
    return f"""<li class="accordion bin {b['id']}" id="{b['id']}"><details><summary>{icon(b['id'])}
<span class="text"><h3>{e(b['name'])}{lucide("chevron-down")}</h3><span class="row" id="row-{b['id']}" data-live>{row(b, marks, now, quarter)}</span></span></summary>
<div class="inside"><div id="status-{b['id']}" data-live>{status(b, marks, now, quarter)}</div>
<p class="tip">{e(b['tip'])}</p>
<h4 class="yes">{lucide("circle-check")}Ja, kasta här</h4><ul class="yes">{yes}</ul>
<h4 class="no">{lucide("circle-x")}Nej, inte här</h4><ul class="no">{no}</ul>
<p class="how"><strong>Gör så här:</strong> {e(b['how'])}</p></div></details>
<div class="act" id="act-{b['id']}" data-live>{actions(b, marks, quarter)}</div>
<div class="note" id="note-{b['id']}" data-live>{note(b, marks, quarter)}</div></li>"""


def upcoming_tours(tours, now):
    out = []
    for t in tours:
        for iso in t["dates"]:
            d = date.fromisoformat(iso)
            if datetime.combine(d, time.fromisoformat(t["end"]), TZ) > now:
                out.append((d, t))
    return sorted(out, key=lambda x: x[0])


def hours(t):
    return f"kl. {t['start'].replace(':', '.')}–{t['end'].replace(':', '.')}"


def mobile_row(tours, now):
    up = upcoming_tours(tours, now)
    if not up:
        return '<span class="day">Nya datum är inte publicerade än</span>'
    d, t = up[0]
    return f'<span class="day">{e(cap(fmt_date(d, now.date())))} <span class="nowrap">{hours(t)}</span></span>'


def mobile(tours, checked, now):
    today, up = now.date(), upcoming_tours(tours, now)
    if not up:
        return f'<p>Datumen visas här när SEOM har lagt ut dem. <a href="{LINKS["seom"]}">Se SEOM:s sida</a></p>'
    d, t = up[0]
    rest = "".join(f"<li>{e(cap(fmt_date(x, today)))}</li>" for x, _ in up[1:])
    more = f'<h4>Fler datum</h4><ul class="dates">{rest}</ul>' if rest else ""
    seen = f'<p class="small">Tiderna kontrollerades hos SEOM {e(mark_text(checked.astimezone(TZ), now))}.</p>' if checked else ""
    return f"""<p><strong>{e(t['place'])}</strong>. Kommer {relative(d, today)}.</p><p><a href="#kalender">Lägg in datumen i din kalender</a></p>{more}{seen}"""


def area_map(quarter):
    """Förenklad karta efter föreningens översiktsbild. Varje ruta väljer kvarteret."""
    names = {b["id"]: b["name"] for b in BINS}
    out = ""
    for street, numbers in ADDRESSES.items():
        for q, nr in numbers.items():
            bins = [b for b in names if b in QUARTERS[q]]
            symbols = "".join(f'<img src="/static/symbol-{b}.webp" width="160" height="160" alt="" loading="lazy">' for b in bins)
            has = "Kärl: " + join([names[b].lower() for b in bins]) if bins else "Inga egna kärl"
            out += f"""<li class="k{q}"><a href="/?kvarter={q}"{' aria-current="true"' if q == quarter else ""}><span class="vh">Kvarter </span><strong>{q}</strong><span class="vh">, {street.split(",")[0]} </span><span class="nr">{nr}</span><span class="symbols">{symbols}</span><span class="vh">. {has}</span></a></li>"""
    return out


def head(title, script):
    return f"""<!doctype html>
<html lang="sv"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{title}</title>
<meta name="description" content="Se hur återvinningskärlen i Karlslunds samfällighetsförening töms, om de är fulla och vad som får kastas var.">
<meta name="color-scheme" content="light dark">
<meta name="theme-color" content="#203c25" media="(prefers-color-scheme: light)">
<meta name="theme-color" content="#0e1511" media="(prefers-color-scheme: dark)">
<link rel="icon" href="/static/icon.svg" type="image/svg+xml"><link rel="apple-touch-icon" href="/static/app-180.png"><link rel="manifest" href="/static/app.webmanifest">
<meta name="apple-mobile-web-app-title" content="Återvinning"><link rel="stylesheet" href="/static/style.css?v={VERSION}">
<script src="/static/{script}?v={VERSION}" defer></script></head>"""


def answers(to, bin_id):
    """Vilka knappar i spelet som är rätt. En del saker får lämnas på två sätt."""
    if bin_id:
        return [bin_id]
    if to.startswith("Matavfall"):
        return ["mat"]
    if to.startswith("Restavfall"):
        return ["rest", "annat"] if "återvinningscentral" in to else ["rest"]
    return ["annat"]


def game():
    """Sorteringsspelet. Frågorna är samma lista som i "Vad ska var?", så att svaren aldrig säger emot sidan."""
    tips = {b["id"]: b["tip"] for b in BINS}
    questions = json.dumps([{"item": n, "bin": bid, "to": to, "why": tips.get(bid, ""), "ok": answers(to, bid)} for n, to, bid, _ in ITEMS], ensure_ascii=False)
    buttons = "".join(f'<button class="btn" data-variant="outline" type="button" data-bin="{b["id"]}" data-name="{e(b["name"])}">{icon(b["id"])}<span>{e(b["name"])}</span></button>' for b in BINS)
    others = "".join(f'<button class="btn" data-variant="outline" type="button" data-bin="{key}"><span class="tile {key}" aria-hidden="true">{lucide(name)}</span><span>{label}</span></button>'
                     for key, name, label in (("mat", "apple", "Matavfall"), ("rest", "trash-2", "Restavfall"), ("annat", "truck", 'Någon annanstans <small>Återvinningscentral, mobila återvinningen, butik …</small>')))
    return head("Sorteringsspelet – Återvinning i Karlslund", "game.js") + f"""<body class="play">
<header class="top"><div><h1>Sorteringsspelet</h1><p><a href="/">Tillbaka till kärlen</a></p></div></header>
<main><noscript><p class="card panel">Spelet behöver JavaScript. Du hittar alla svar under <a href="/#sortera">Vad ska var?</a></p></noscript>
<div class="card panel" id="game" data-questions="{e(questions)}" hidden>
<div id="progress" aria-hidden="true"></div>
<div id="ask"><p id="count"></p><h2 id="item" tabindex="-1"></h2><p>Var ska det?</p>
<div class="choices">{buttons}{others}</div></div>
<div id="answer" hidden><h2 id="verdict" tabindex="-1"></h2><div id="right"></div><p id="why"></p><p id="streak"></p><button class="btn" type="button" id="go">Nästa</button></div>
<div id="done" hidden><h2 id="score" tabindex="-1"></h2><p id="best"></p><p id="cheer"></p><ul id="missed"></ul><button class="btn" type="button" id="again">Spela igen</button><p><a href="/">Tillbaka till kärlen</a></p></div>
</div></main></body></html>"""


# Visas tills alla kärl har ett bekräftat schema i content.py och försvinner sedan av sig själv.
NOTICE = '<aside class="notice" aria-label="Om sidan"><p><strong>Sidan är inte helt klar.</strong> Några tömningsdatum saknas. Vi har frågat SEOM och Verdis.</p></aside>\n'


def render(store, now, notice="", quarter=None, voter=""):
    now = now.astimezone(TZ)
    marks = tally(store.votes(), voter, now)
    cards = "".join(card(b, marks, now, quarter) for b in BINS)
    options = '<option value="0">Välj ditt kvarter</option>' + "".join(
        f'<optgroup label="{street}">' + "".join(
            f'<option value="{q}"{" selected" if q == quarter else ""}>Kvarter {q}, nr {nr}</option>' for q, nr in numbers.items()) + "</optgroup>"
        for street, numbers in ADDRESSES.items())
    items = "".join(
        f'<li data-s="{e((n + " " + w + " " + to).lower())}"><span>{e(n)}</span> '
        + (f'<a class="chip {bid}" href="#{bid}">{e(to)}<span class="vh">-kärlet</span></a>' if bid else f'<strong>{e(to)}</strong>') + "</li>"
        for n, to, bid, w in ITEMS)
    return head("Återvinning i Karlslund", "app.js") + f"""<body>
<a class="skip" href="#innehall">Hoppa till innehållet</a>
{NOTICE if any(not b["rule"] for b in BINS) else ""}<header class="top"><div><h1>Återvinning i Karlslund</h1>
<p id="next" data-live>{next_mobile(store.tours(), now)}</p></div></header>
{SCENE}
<p id="msg" role="status">{e(notice)}</p>
<dialog id="ask" aria-labelledby="ask-title" aria-describedby="ask-text"><h2 id="ask-title"></h2><p id="ask-text"></p>
<div class="answers"><button class="btn" type="button" id="ask-yes"></button><button class="btn" data-variant="outline" type="button" id="ask-no">Avbryt</button></div></dialog>
<main id="innehall" tabindex="-1">
<section aria-labelledby="h-karl"><h2 id="h-karl" class="vh">Våra kärl</h2>
<form class="pick" method="get" action="/"><label for="kvarter" class="vh">Mitt kvarter</label><select class="select" id="kvarter" name="kvarter">{options}</select><noscript><button class="btn" data-variant="outline" type="submit">Visa</button></noscript></form>
<ul class="card list">{cards}</ul>
<p class="who">Ledigt betyder att ingen har markerat kärlet som fullt.</p>
<p class="who">Kärlen töms av <strong>{COLLECTOR}</strong>, på uppdrag av föreningen. Mat- och restavfall sköts av SEOM.</p></section>
<section aria-labelledby="h-mer"><h2 id="h-mer">Mer hjälp</h2><div class="card list accordion help">
<details id="mobila"><summary>{lucide("truck")}<span class="text"><h3>Mobila återvinningen</h3><span class="row" id="row-mobile" data-live>{mobile_row(store.tours(), now)}</span></span>{lucide("chevron-down")}</summary>
<div class="inside"><div id="mobile" data-live>{mobile(store.tours(), store.checked(), now)}</div>
<h4 class="yes">{lucide("circle-check")}Ta med hit</h4><ul class="yes"><li>Trasiga småmöbler, porslin och saker av hårdplast</li><li>Elsaker, högst stora som en mikrovågsugn</li><li>Färg, kemikalier, lampor och batterier</li><li>Wellpapp, textilier och lite trädgårdsavfall</li><li>Hela saker till återbruk</li></ul>
<h4 class="no">{lucide("circle-x")}Inte hit</h4><ul class="no"><li>Förpackningar<span class="to">Våra kärl eller återvinningsstation</span></li><li>Vitvaror<span class="to">SEOM hämtar. Beställ hos SEOM</span></li><li>Däck, gips och impregnerat trä<span class="to">Fråga Sörab</span></li></ul></div></details>
<a class="link-row" href="/spel">{lucide("gamepad-2")}<span class="text"><strong>Sorteringsspelet</strong><span class="go">Lär dig vad som ska var</span></span>{lucide("arrow-right")}</a>
<details id="app"><summary>{lucide("smartphone")}<span class="text"><h3>Spara sidan på mobilen</h3></span>{lucide("chevron-down")}</summary><div class="inside">
<p>Lägg sidan bland dina appar, så öppnar du den med ett tryck. Du behöver inte ladda ned något från en appbutik.</p>
<button class="btn" type="button" id="install" hidden>Lägg till på mobilen</button>
<h4>iPhone och iPad</h4>
<ol class="num"><li>Öppna sidan i Safari.</li><li>Tryck på Dela, fyrkanten med en pil uppåt. Ser du den inte? Tryck först på de tre prickarna.</li><li>Bläddra nedåt och tryck på Lägg till på hemskärmen.</li><li>Tryck på Lägg till.</li></ol>
<h4>Android</h4>
<ol class="num"><li>Öppna sidan i Chrome.</li><li>Tryck på de tre prickarna till höger om adressfältet.</li><li>Tryck på Installera och skapa genväg och sedan på Installera.</li></ol>
<p class="small">Menyerna kan se lite olika ut i olika versioner. Du kan behöva välja kvarter en gång till första gången.</p></div></details>
<details id="kalender"><summary>{lucide("calendar-plus")}<span class="text"><h3>Lägg in i din kalender</h3></span>{lucide("chevron-down")}</summary><div class="inside">
<p>Få mobila återvinningens datum i din egen kalender. Nya datum kommer med automatiskt. Kärlens tömningar ingår inte.</p>
<p><strong>Kalenderns adress:</strong></p>
<p class="url" id="icsurl">https://{ICS}</p>
<button class="btn" data-variant="outline" type="button" id="copy" hidden>Kopiera adressen</button>
<h4>iPhone och iPad</h4>
<p><a class="btn" data-variant="outline" href="webcal://{ICS}">Prenumerera direkt</a></p>
<p>Fungerar inte knappen? Öppna appen Kalender och gör så här:</p>
<ol class="num"><li>Tryck på Kalendrar.</li><li>Tryck på Lägg till kalender och sedan Lägg till prenumerationskalender.</li><li>Klistra in adressen och följ stegen.</li></ol>
<h4>Google Kalender (även Android)</h4>
<p>Det här måste göras i en webbläsare på en dator. Det går inte i appen.</p>
<ol class="num"><li>Öppna <a href="https://calendar.google.com/">calendar.google.com</a>.</li><li>Klicka på plustecknet bredvid Andra kalendrar och välj Från webbadress.</li><li>Klistra in adressen och klicka på Lägg till kalender.</li></ol>
<h4>Outlook på webben</h4>
<ol class="num"><li>Öppna kalendern och välj Lägg till kalender.</li><li>Välj Prenumerera från webben.</li><li>Klistra in adressen och välj Importera.</li></ol>
<p class="small">Knapparna kan heta lite olika i olika versioner. Ändringar kan dröja ett dygn eller mer innan de syns.</p></div></details>
<details id="karta"><summary>{lucide("map")}<span class="text"><h3>Karta över kvarteren</h3></span>{lucide("chevron-down")}</summary><div class="inside">
<p>Hitta din adress och tryck på kvarteret för att välja det. Symbolerna visar vilka kärl som står där.</p>
<div class="map"><span class="road viby" aria-hidden="true">Vibyvägen</span><span class="road rv" aria-hidden="true">Rättviksvägen</span><span class="road kv" aria-hidden="true">Karlslundsvägen</span>
<ul id="rutor" data-live>{area_map(quarter)}</ul></div>
<p><strong>Rättviksvägen:</strong> kvarter 1–6 har udda nummer, kvarter 10 har jämna.</p>
<p><strong>Karlslundsvägen:</strong> kvarter 7 och 8 har jämna nummer, kvarter 9 har udda.</p>
<p>Tidningskärlet står mellan kvarter 4 och 5.</p>
<p class="small">Kartan är förenklad och visar inte exakta avstånd.</p></div></details>
<details id="sortera"><summary>{lucide("search")}<span class="text"><h3>Vad ska var?</h3></span>{lucide("chevron-down")}</summary><div class="inside">
<p><strong>Förpackningar</strong> ska i våra kärl. <strong>Saker</strong>, som leksaker, hinkar och dricksglas, ska inte i kärlen även om de är av plast, metall eller glas.</p>
<p>Fel sortering kan göra att kärlen inte töms eller att avgiften höjs.</p>
<div id="searchbox" hidden><label for="q">Sök på det du ska kasta</label><input class="input" id="q" type="search" autocomplete="off" name="q" placeholder="Till exempel schampoflaska…">
<p id="hits" role="status"></p></div>
<ul class="items" id="items">{items}</ul>
<p class="small">Råden följer <a href="{LINKS['guide']}">Sörabs sorteringsguide</a>. Där finns fler saker.</p></div></details>
<details id="fullt"><summary>{lucide("circle-alert")}<span class="text"><h3>Om det är fullt</h3></span>{lucide("chevron-down")}</summary><div class="inside">
<p>Ställ inget på marken och lägg inget i fel kärl. Krossat glas kan skada tassar, fötter och däck.</p>
<ul class="steps"><li><strong>Gå till ett annat kvarter.</strong> Du får använda alla kärl i föreningen.</li>
<li><strong>Spara hemma</strong> till nästa tömning.</li>
<li><strong>Åk till en återvinningsstation</strong>, till exempel vid Norrvikens station, Stationsallén 2. <a href="{LINKS['sopor']}">Hitta fler på sopor.nu</a></li>
<li><strong>Åk till en återvinningscentral</strong> om du har mycket eller stora saker: Smedby (Karins väg 2, Upplands Väsby) eller Hagby (Frestavägen 10, Täby). <a href="{LINKS['avc']}">Se öppettider hos Sörab</a></li></ul></div></details>
</div></section>
</main>
<footer><h2>Om markeringarna</h2>
<p>Det är vi grannar som markerar när ett kärl är fullt. Ingen kan se vem som har gjort det.</p>
<p>Du kan ångra din egen markering. Markerar två grannar ledigt försvinner alla markeringar för kärlet. Annars försvinner de av sig själva på tömningsdagen, eller efter 14 dagar om vi inte vet dagen.</p>
<p>Om sopbilen är försenad syns det inte här.</p></footer>
</body></html>"""
