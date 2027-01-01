"""Allt som styrelsen kan behöva ändra: kärl, tömningsdagar och sorteringsråd.

Sorteringsråden följer Sörabs sorteringsguide (sorab.se/sorteringsguiden), läst 2027-01-01.
Korkar: Sörab "Frågor och svar" och "Nu ska plastkorkarna sitta fast", samt sopor.nu 2024-05-03.
Att det finns ett kärl för tidningar och returpapper står i föreningens trivselregler, april 2026.
"""
from datetime import date

# Vem som tömmer förpackningskärlen, enligt föreningens brev i september 2026. NÅS tar över under våren 2027 (seom.se).
COLLECTOR = "Verdis"

# Möjliga nästa dagar innan schemat är bekräftat: v. 53 och v. 1 är båda ojämna, så det är antingen veckan efter
# eller 14 dagar efter. Visas till och med den första dagen. Ta bort när rule är satt.
MAYBE_TUE = (date(2027, 1, 5), date(2027, 1, 12))
MAYBE_WED = (date(2027, 1, 6), date(2027, 1, 13))

# rule är None tills vi har ett bekräftat datum. Då visas texten i "usual" i stället för ett datum.
# Bekräftat datum läggs in så här: {"type": "interval", "anchor": date(2027, 1, 12), "days": 14}

NEWS = "Tidningskärlet mellan kvarter 4 och 5, eller Norrvikens station"

BINS = [
    {
        "id": "plast", "name": "Plast", "full_name": "Plastförpackningar",
        "rule": None, "usual": "varannan tisdag", "maybe": MAYBE_TUE,
        "tip": "Både mjuk och hård plast går bra, så länge det är en förpackning.",
        "yes": ["Plastpåsar, chipspåsar och plastfolie", "Flaskor och burkar, till exempel schampo och diskmedel",
                "Tråg för kött och fisk", "Små hinkar, till exempel för sylt", "Små bitar frigolit"],
        "no": [("Leksaker, galgar, blomkrukor och andra saker av plast", "Återvinningscentral eller mobila återvinningen"),
               ("Stora hinkar och backar", "Återvinningscentral eller mobila återvinningen"),
               ("Pantflaskor", "Pantas i butik")],
        "how": "Ta av korkar och lock på plastförpackningar och lägg dem också här. Töm ur påsen så att allt ligger löst.",
    },
    {
        "id": "metall", "name": "Metall", "full_name": "Metallförpackningar",
        "rule": None, "usual": "varannan tisdag", "maybe": MAYBE_TUE,
        "tip": "Burkar, tuber och lock. Även små saker som kapsyler.",
        "yes": ["Konservburkar", "Kapsyler och metallock", "Tuber, till exempel kaviar", "Aluminiumformar som maten köptes i"],
        "no": [("Stekpannor, bestick och verktyg", "Återvinningscentral eller mobila återvinningen"),
               ("Burkar med färg eller lim kvar", "Farligt avfall: mobila återvinningen"),
               ("Folie från rulle", "Återvinningscentral eller mobila återvinningen"),
               ("Chipspåsar", "Plastkärlet"), ("Pantburkar", "Pantas i butik")],
        "how": "Töm burkar och tuber. Låt korken sitta kvar på kaviartuben.",
    },
    {
        "id": "fargat-glas", "name": "Färgat glas", "full_name": "Färgade glasförpackningar",
        "rule": None, "usual": "varannan onsdag", "maybe": MAYBE_WED,
        "tip": "Gröna, bruna och andra färgade flaskor och burkar.",
        "yes": ["Vinflaskor av färgat glas", "Färgade flaskor för olja och vinäger", "Färgade glasburkar"],
        "no": [("Dricksglas, porslin och keramik", "Återvinningscentral eller mobila återvinningen"),
               ("Glödlampor", "Mobila återvinningen eller butik"), ("Pantflaskor", "Pantas i butik")],
        "how": "Töm förpackningen. Ta av lock och kork om det går utan verktyg, och sortera dem för sig. Sitter något fast får det vara kvar.",
    },
    {
        "id": "ofargat-glas", "name": "Ofärgat glas", "full_name": "Ofärgade glasförpackningar",
        "rule": None, "usual": "varannan onsdag", "maybe": MAYBE_WED,
        "tip": "Flaskor och burkar av glas utan färg.",
        "yes": ["Syltburkar och såsburkar", "Barnmatsburkar", "Flaskor av ofärgat glas"],
        "no": [("Dricksglas, porslin och keramik", "Återvinningscentral eller mobila återvinningen"),
               ("Glödlampor", "Mobila återvinningen eller butik"), ("Pantflaskor", "Pantas i butik")],
        "how": "Töm förpackningen. Ta av lock och kork om det går utan verktyg, och sortera dem för sig. Sitter något fast får det vara kvar.",
    },
    {
        "id": "papper", "name": "Papp", "full_name": "Pappersförpackningar",
        "rule": None, "usual": "varannan vecka",
        "tip": "Förpackningar av papp och papper. Inga tidningar och inga plastpåsar.",
        "yes": ["Mjölk- och juicekartonger", "Flingpaket och pastapaket", "Papperskassar och mjölpåsar",
                "Rena pizzakartonger", "Små lådor av wellpapp", "Presentpapper utan snören"],
        "no": [("Plastpåsar och plastfickor", "Plastkärlet"), ("Tidningar och reklam", NEWS),
               ("Kuvert, servetter och hushållspapper", "Restavfall (gröna kärlet)"), ("Stora kartonger av wellpapp", "Återvinningscentral eller mobila återvinningen")],
        "how": "Töm förpackningen. Plastkorken på mjölk och juice får sitta kvar. Tar du av den och lägger den i plastkärlet återvinns även korken.",
    },
]
BIN_BY_ID = {b["id"]: b for b in BINS}

# Vilka kärl som står var, enligt föreningens utskick i september 2026.
QUARTERS = {
    1: ["papper", "plast"],
    2: ["metall", "ofargat-glas", "fargat-glas"],
    3: ["papper", "plast"],
    4: ["papper", "plast"],
    5: ["plast", "ofargat-glas", "fargat-glas"],
    6: ["papper"],
    7: ["papper"],
    8: ["plast"],
    9: ["papper", "plast", "metall", "ofargat-glas", "fargat-glas"],
    10: ["metall"],
}
SHARED = [{1, 2}, {3}, {4}, {5, 6, 10}, {7, 8}, {9}]  # kvarter som delar kärl
PLACES = {f"{q}-{b}": (q, b) for q, bins in QUARTERS.items() for b in bins}


# Adresser enligt föreningens översiktsbild. Udda och jämna nummer ligger i olika kvarter.
ADDRESSES = {
    "Rättviksvägen, udda nummer": {1: "1–17", 2: "19–39", 3: "41–59", 4: "61–81", 5: "83–103", 6: "105–127"},
    "Rättviksvägen, jämna nummer": {10: "36–66"},
    "Karlslundsvägen, udda nummer": {9: "15–39"},
    "Karlslundsvägen, jämna nummer": {8: "2–24", 7: "26–48"},
}


def quarters_with(bin_id):
    return [q for q, bins in QUARTERS.items() if bin_id in bins]


def home_quarter(bin_id, quarter):
    """Kvarteret där den som bor i `quarter` har sitt kärl, eller None om det saknas."""
    group = next((g for g in SHARED if quarter in g), set())
    return next((q for q in quarters_with(bin_id) if q in group), None)

AVC = "Återvinningscentral eller mobila återvinningen"
REST = "Restavfall (gröna kärlet)"
PANT = "Panta i butik"
# (sak, vart den ska, kärl-id eller None, extra sökord)
ITEMS = [
    ("Bananskal", "Matavfall (bruna kärlet)", None, "fruktskal kompost"),
    ("Barnmatsburk av glas", "Ofärgat glas", "ofargat-glas", ""),
    ("Batterier", "Mobila återvinningen eller butik", None, "batteri"),
    ("Blomkruka av plast", AVC, None, "kruka hårdplast"),
    ("Blöja", REST, None, ""),
    ("Bröd", "Matavfall (bruna kärlet)", None, "brödrester kompost"),
    ("Bubbelplast", "Plast", "plast", ""),
    ("CD-fodral", AVC, None, "skiva hårdplast"),
    ("Chipspåse", "Plast", "plast", "godispåse"),
    ("Diskborste", "Restavfall, eller återvinningscentral", None, "hårdplast"),
    ("Dricksglas", AVC, None, "glas vinglas"),
    ("Eltandborste", "Elavfall: mobila återvinningen eller butik", None, "elektronik"),
    ("Flingpaket", "Papp", "papper", "müsli kartong"),
    ("Flyttkartong", AVC, None, "låda papp wellpapp kartong"),
    ("Frigolit, små bitar", "Plast", "plast", "cellplast"),
    ("Frigolit, stora bitar", "Återvinningscentral", None, "cellplast"),
    ("Färgburk med färg kvar", "Farligt avfall: återvinningscentral eller mobila återvinningen", None, "målarfärg"),
    ("Galge av plast", AVC, None, "hårdplast klädhängare"),
    ("Glödlampa", "Mobila återvinningen eller butik", None, "lampa led"),
    ("Hink, liten (till exempel sylt)", "Plast", "plast", "hårdplast"),
    ("Hink, stor", AVC, None, "hårdplast balja"),
    ("Hushållspapper", REST, None, "torkpapper"),
    ("Juicekartong", "Papp", "papper", "tetra"),
    ("Kaffefilter och kaffesump", "Matavfall (bruna kärlet)", None, "kompost"),
    ("Kapsyl av metall", "Metall", "metall", ""),
    ("Kattsand", REST, None, ""),
    ("Kaviartub", "Metall", "metall", "tub"),
    ("Kläder, hela och rena", "Återbruk", None, "textil tyg lakan"),
    ("Kläder, trasiga eller smutsiga", "Restavfall, eller återvinningscentral", None, "textil tyg strumpor underkläder"),
    ("Konservburk", "Metall", "metall", "burk"),
    ("Kork av plast", "Plast", "plast", "lock"),
    ("Kuvert", REST, None, "brev post"),
    ("Kvitto", REST, None, ""),
    ("Köttråg", "Plast", "plast", "tråg förpackning"),
    ("Leksak av plast", AVC, None, "hårdplast lego"),
    ("Leksak med batteri", "Elavfall: återvinningscentral eller mobila återvinningen", None, "elektronik"),
    ("Läskburk eller PET-flaska med pant", PANT, None, "öl aluminium"),
    ("Matrester", "Matavfall (bruna kärlet)", None, "kompost mat skal"),
    ("Mjölkkartong", "Papp", "papper", "tetra"),
    ("Paketkartong, liten", "Papp", "papper", "papp wellpapp näthandel låda"),
    ("Paketkartong, stor", AVC, None, "papp wellpapp näthandel låda tv möbel"),
    ("Papperskasse", "Papp", "papper", "påse"),
    ("Penna", REST, None, "bläckpenna blyertspenna"),
    ("Pizzakartong, ren", "Papp", "papper", ""),
    ("Plastpåse", "Plast", "plast", "kasse mjukplast"),
    ("Plåster", REST, None, ""),
    ("Porslin och keramik", AVC, None, "tallrik mugg kopp"),
    ("Presentpapper", "Papp", "papper", "julklapp omslag"),
    ("Räkskal", "Matavfall (bruna kärlet)", None, "skaldjur kompost"),
    ("Schampoflaska", "Plast", "plast", "hårdplast duschkräm tvål"),
    ("Servett", REST, None, ""),
    ("Stekpanna", AVC, None, "kastrull metall"),
    ("Syltburk av glas", "Ofärgat glas", "ofargat-glas", "burk"),
    ("Tandborste", REST, None, ""),
    ("Tandkrämstub av plast", "Plast", "plast", "tub"),
    ("Telefon, laddare och ljusslinga", "Elavfall: återvinningscentral, mobila återvinningen eller butik", None, "elektronik mobil sladd"),
    ("Tepåse", "Matavfall (bruna kärlet)", None, "kompost"),
    ("Tidningar och reklam", NEWS, None, "broschyr magasin papper"),
    ("Toalettrulle", "Papp", "papper", "hushållsrulle papprulle"),
    ("Tuggummi", REST, None, ""),
    ("Tvättmedelsflaska", "Plast", "plast", "hårdplast diskmedel"),
    ("Vinflaska, färgad", "Färgat glas", "fargat-glas", "flaska grön brun"),
    ("Vinflaska, ofärgad", "Ofärgat glas", "ofargat-glas", "flaska"),
    ("Vitvaror", "SEOM hämtar. Beställ hos SEOM", None, "kylskåp frys tvättmaskin spis torktumlare"),
    ("Äggkartong", "Papp", "papper", ""),
    ("Äggskal", "Matavfall (bruna kärlet)", None, "ägg kompost"),
]

LINKS = {
    "seom": "https://www.seom.se/avfall-och-atervinning/atervinning/mobila-atervinningscentralen/",
    "avc": "https://www.sorab.se/start/hushall/vara-anlaggningar/",
    "guide": "https://www.sorab.se/sorteringsguiden/",
    "sopor": "https://www.sopor.nu/",
}
from datetime import date

