import json
import sqlite3
from contextlib import closing
from datetime import datetime, timedelta

from .seom import SEED

NEEDED = 2  # så många måste säga att det finns plats


class Store:
    def __init__(self, path):
        self.path = str(path)
        with closing(self._db()) as db, db:
            db.execute("CREATE TABLE IF NOT EXISTS votes (bin TEXT, voter TEXT, state TEXT NOT NULL, at TEXT NOT NULL, PRIMARY KEY (bin, voter))")
            db.execute("CREATE TABLE IF NOT EXISTS tours (year INTEGER PRIMARY KEY, body TEXT NOT NULL)")
            db.execute("CREATE TABLE IF NOT EXISTS meta (key TEXT PRIMARY KEY, value TEXT NOT NULL)")
            db.execute("INSERT OR IGNORE INTO tours VALUES (?, ?)", (SEED["year"], json.dumps(SEED)))

    def _db(self):
        return sqlite3.connect(self.path, timeout=10)

    def votes(self):
        """{kärl: [(vem, "fullt" eller "plats", när), ...]}"""
        out = {}
        with closing(self._db()) as db:
            for b, who, state, at in db.execute("SELECT bin, voter, state, at FROM votes"):
                out.setdefault(b, []).append((who, state, datetime.fromisoformat(at)))
        return out

    def vote(self, bin_id, voter, state, now):
        """En röst per webbläsare. Säger NEEDED personer att det finns plats tas alla markeringar bort.
        Ett nytt "fullt" nollställer räkningen, så att den senaste uppgiften gäller."""
        with closing(self._db()) as db, db:
            db.execute("DELETE FROM votes WHERE at < ?", ((now - timedelta(days=15)).isoformat(),))
            if state == "fullt":
                db.execute("DELETE FROM votes WHERE bin = ? AND state = 'plats'", (bin_id,))
            db.execute("INSERT OR REPLACE INTO votes VALUES (?, ?, ?, ?)", (bin_id, voter, state, now.isoformat()))
            if db.execute("SELECT count(*) FROM votes WHERE bin = ? AND state = 'plats'", (bin_id,)).fetchone()[0] >= NEEDED:
                db.execute("DELETE FROM votes WHERE bin = ?", (bin_id,))

    def unvote(self, bin_id, voter):
        """Ångra: tar bara bort den egna rösten."""
        with closing(self._db()) as db, db:
            db.execute("DELETE FROM votes WHERE bin = ? AND voter = ?", (bin_id, voter))

    def save_tour(self, tour, now):
        # Sparas per år: när SEOM byter till nästa års lista finns decembers datum kvar.
        with closing(self._db()) as db, db:
            db.execute("INSERT OR REPLACE INTO tours VALUES (?, ?)", (tour["year"], json.dumps(tour)))
            db.execute("INSERT OR REPLACE INTO meta VALUES ('checked', ?)", (now.isoformat(),))

    def tours(self):
        with closing(self._db()) as db:
            return [json.loads(b) for (b,) in db.execute("SELECT body FROM tours ORDER BY year")]

    def checked(self):
        with closing(self._db()) as db:
            row = db.execute("SELECT value FROM meta WHERE key = 'checked'").fetchone()
        return datetime.fromisoformat(row[0]) if row else None
