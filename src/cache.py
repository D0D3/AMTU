"""Cache disque des recherches et limiteur de débit."""
import json
import logging
import os
import threading
import time
from pathlib import Path

logger = logging.getLogger(__name__)

FOUND_TTL = 90 * 86400
NOT_FOUND_TTL = 3 * 86400
MISS = object()


class Cache:
    def __init__(self, path: Path):
        self.path = Path(path)
        self._lock = threading.Lock()
        try:
            self._data = json.loads(self.path.read_text(encoding='utf-8'))
        except FileNotFoundError:
            self._data = {}
        except (OSError, ValueError) as error:
            logger.warning("Cache illisible, ignoré : %s", error)
            self._data = {}

    def get(self, key: str):
        """Retourne la valeur, None pour « non trouvé », ou MISS."""
        with self._lock:
            entry = self._data.get(key)
        value = entry and entry['value']
        outdated = isinstance(value, dict) and 'source' in value and 'url' not in value  # sans lien
        if not entry or outdated:
            return MISS
        complete = value is not None and not (isinstance(value, dict)
                                              and value.get('catalog_number', '') is None)
        ttl = FOUND_TTL if complete else NOT_FOUND_TTL
        return entry['value'] if time.time() - entry['at'] < ttl else MISS

    def set(self, key: str, value) -> None:
        with self._lock:
            self._data[key] = {'at': time.time(), 'value': value}

    def save(self) -> None:
        with self._lock:
            try:
                temporary = self.path.with_suffix('.tmp')
                temporary.write_text(json.dumps(self._data, ensure_ascii=False), encoding='utf-8')
                os.replace(temporary, self.path)
            except OSError as error:
                logger.warning("Cache non enregistré : %s", error)


class RateLimiter:
    """Espace les requêtes d'un service, tous threads confondus."""

    def __init__(self, interval: float):
        self.interval = interval
        self._lock = threading.Lock()
        self._next = 0.0

    def wait(self) -> None:
        with self._lock:
            now = time.monotonic()
            delay = self._next - now
            self._next = max(now, self._next) + self.interval
        if delay > 0:
            time.sleep(delay)
