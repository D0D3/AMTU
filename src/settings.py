"""Réglages et clés d'API dans un seul fichier (droits 600)."""
import copy
import json
import logging
import os
from pathlib import Path

logger = logging.getLogger(__name__)

DEFAULTS = {
    'services': {'musicbrainz': True, 'discogs': False, 'itunes': True},
    'discogs': {'token': '', 'consumer_key': '', 'consumer_secret': ''},
    'musicbrainz': {'contact': ''},   # propre à chaque utilisateur, demandé par MusicBrainz
    'keep_existing': True,
    'view': 'table',
    'theme': '',          # '' = comme le système, 'light' ou 'dark'
    'language': 'fr',
}


def _read(path: Path) -> dict:
    try:
        data = json.loads(Path(path).read_text(encoding='utf-8'))
        return data if isinstance(data, dict) else {}
    except FileNotFoundError:
        return {}
    except (OSError, ValueError) as error:
        logger.error("Fichier illisible %s : %s", path, error)
        return {}


class Settings:
    def __init__(self, path: Path, legacy_config: Path = None, legacy_keys: Path = None):
        self.path = Path(path)
        self.data = copy.deepcopy(DEFAULTS)
        if self.path.exists():
            self.merge(_read(self.path))
        else:
            self._migrate(legacy_config, legacy_keys)

    def merge(self, loaded: dict) -> None:
        """Fusionne en ignorant les valeurs vides et les clés inconnues."""
        for key, default in DEFAULTS.items():
            value = loaded.get(key)
            if isinstance(default, dict):
                if isinstance(value, dict):
                    self.data[key].update(
                        {k: v for k, v in value.items() if k in default and v != ''})
            elif value is not None:
                self.data[key] = value

    def _migrate(self, legacy_config, legacy_keys) -> None:
        """Reprend les anciens fichiers, sans les modifier."""
        keys = _read(legacy_keys) if legacy_keys else {}
        config = _read(legacy_config) if legacy_config else {}
        self.merge(keys)
        self.merge({
            'services': config.get('services'),
            'discogs': {'token': config.get('discogs_token', '')},
        })
        if keys or config:
            self.save()

    def save(self) -> None:
        temporary = self.path.with_suffix('.tmp')
        descriptor = os.open(temporary, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
        with os.fdopen(descriptor, 'w', encoding='utf-8') as file:
            json.dump(self.data, file, indent=2)
        os.chmod(temporary, 0o600)
        os.replace(temporary, self.path)
