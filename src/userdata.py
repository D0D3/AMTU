"""Données personnelles : dans le profil de l'utilisateur, hors du programme."""
import json
import os
import shutil
from pathlib import Path

FILES = ('settings.json', 'genre_mappings.json', 'cache.json', 'api_keys.json', 'set_api_config.json')
EMPTY_MAPPINGS = {'genres': {}, 'labels': {}, 'artists': {}}


def prepare(config_dir: Path, old_dir: Path) -> list:
    """Reprend les fichiers de l'ancien emplacement (copie, sans les modifier).

    Un fichier déjà présent dans le profil n'est jamais remplacé.
    """
    config_dir, old_dir = Path(config_dir), Path(old_dir)
    config_dir.mkdir(parents=True, exist_ok=True)
    copied = []
    for name in FILES:
        source, target = old_dir / name, config_dir / name
        if source.is_file() and not target.exists():
            shutil.copyfile(source, target)
            os.chmod(target, 0o600)       # certains contiennent des clés
            copied.append(name)
    mappings = config_dir / 'genre_mappings.json'
    if not mappings.exists():
        mappings.write_text(json.dumps(EMPTY_MAPPINGS, indent=2), encoding='utf-8')
    return copied
