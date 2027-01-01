# Återvinning i Karlslund

Visar när kärlen töms, om de är fulla, vad som får kastas var och när mobila återvinningen kommer.

- Starta: `python3 -m app.server` och öppna http://localhost:8097
- Testa: `python3 -m unittest discover tests`
- Ändra kärl, tömningsdagar eller sorteringsråd: `app/content.py`
- SEOM:s turlista läses en gång i veckan, och nästa dag igen om det misslyckas. `/health` svarar 503 om det inte har lyckats på tre veckor.
- Uppgifter om fulla kärl tas bort kl. 07 på tömningsdagen, eller efter 14 dagar om datumet är okänt (`app/schedule.py`).
- Kalenderfil att prenumerera på: `/mobila-atervinningen.ics`. Den följer SEOM:s turlista automatiskt.
- Sorteringsspelet: `/spel`. Frågorna hämtas från `ITEMS` i `app/content.py`.
- Vilka kärl som står i vilket kvarter: `QUARTERS` och `SHARED` i `app/content.py`.
- Tömningsdatum: fyll i `rule` per kärl i `app/content.py` när de är bekräftade. Tills dess visas texten i `usual`.
- Symbolerna är Avfall Sveriges gemensamma system. Ikoner och färger får inte ändras.
- Kalenderfilen ska vara neutral (används även av andra än boende): nämn inte föreningen eller den här sidan i `app/ics.py`. Den nås via `www.wieselberg.se/mobila-atervinningen.ics`.
- `/health` larmar om SEOM inte kunnat läsas på tre veckor, eller om nästa års datum saknas 30 dagar efter årets sista.
- Ikonerna under "Mer hjälp" kommer från Lucide (ISC-licens) och ligger i `app/lucide.py`.
- Utseendet byggs med Tailwind och Basecoat (shadcn utan React). Ändra i `ui/style.css` och kör `cd ui && npm ci && npm run build`. Resultatet, `app/static/style.css`, ska inte ändras för hand. Servern behöver varken Node eller npm.
- Säger två personer "Det finns plats" tas alla markeringar för kärlet bort. Antalet är `NEEDED` i `app/store.py`.
