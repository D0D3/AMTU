"""Table de travail (SQLite) : ce qui doit survivre à la fermeture de l'application.

Les tags restent dans les MP3 ; la table garde l'état de chaque ligne, les sources,
la marque « vérifié » et les champs saisis à la main.
"""
import json
import logging
import sqlite3
import threading

logger = logging.getLogger(__name__)

SCHEMA = """
CREATE TABLE IF NOT EXISTS tracks (path TEXT PRIMARY KEY, data TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS meta (key TEXT PRIMARY KEY, value TEXT NOT NULL);
"""


class WorkTable:
    def __init__(self, path=None):
        """Sans chemin, ou si le fichier est inutilisable : en mémoire seulement."""
        self._lock = threading.Lock()
        try:
            self._db = self._open(str(path or ':memory:'))
        except (OSError, sqlite3.Error) as error:
            logger.warning("Table de travail inutilisable, session non conservée : %s", error)
            self._db = self._open(':memory:')

    @staticmethod
    def _open(name):
        db = sqlite3.connect(name, check_same_thread=False)
        db.executescript(SCHEMA)
        return db

    def _write(self, sql, values=()):
        with self._lock:
            try:
                with self._db:
                    self._db.execute(sql, values)
            except sqlite3.Error as error:
                logger.warning("Table de travail non enregistrée : %s", error)

    def _read(self, sql, values=()):
        with self._lock:
            try:
                return self._db.execute(sql, values).fetchall()
            except sqlite3.Error as error:
                logger.warning("Table de travail illisible : %s", error)
                return []

    def get(self, path: str):
        rows = self._read("SELECT data FROM tracks WHERE path = ?", (path,))
        return json.loads(rows[0][0]) if rows else None

    def put(self, path: str, data: dict) -> None:
        self._write("REPLACE INTO tracks VALUES (?, ?)", (path, json.dumps(data, ensure_ascii=False)))

    def session(self):
        """Dernier dossier ouvert et ses lignes connues, ou None."""
        found = self._read("SELECT value FROM meta WHERE key = 'directory'")
        if not found:
            return None
        directory = found[0][0]
        rows = [json.loads(data) for path, data in self._read("SELECT path, data FROM tracks")
                if path.startswith(directory.rstrip('/') + '/')]
        return {'directory': directory, 'total': len(rows),
                'verified': sum(bool(r.get('verified')) for r in rows)} if rows else None

    def set_directory(self, directory: str) -> None:
        self._write("REPLACE INTO meta VALUES ('directory', ?)", (directory,))

    def clear(self) -> None:
        self._write("DELETE FROM tracks")
        self._write("DELETE FROM meta")
