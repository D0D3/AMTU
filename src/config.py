import os
import sys
from pathlib import Path

# Chemin racine du projet (2 niveaux au-dessus car nous sommes dans src/config.py)
ROOT_DIR = Path(__file__).parent.parent

# Ce qui est fourni avec le programme, remplacé à chaque mise à jour
I18N_DIR = ROOT_DIR / 'i18n'
SRC_DIR = ROOT_DIR / 'src'
DOCS_DIR = ROOT_DIR / 'docs'
OLD_CONFIG_DIR = ROOT_DIR / 'config'      # ancien emplacement des données personnelles

# Ce qui appartient à l'utilisateur : jamais touché par une mise à jour
USER_DIR = Path(os.environ.get('AMTU_HOME') or (
    Path.home() / 'Library' / 'Application Support' / 'AMTU' if sys.platform == 'darwin'
    else Path.home() / '.amtu'))
CONFIG_DIR = USER_DIR / 'config'
LOGS_DIR = USER_DIR / 'logs'
WORK_FILE = USER_DIR / 'work.db'       # table de travail

GENRE_MAPPINGS_FILE = CONFIG_DIR / 'genre_mappings.json'
# anciens fichiers de clés, encore lus à la première ouverture
API_CONFIG_FILE = CONFIG_DIR / 'set_api_config.json'
API_KEYS_FILE = CONFIG_DIR / 'api_keys.json'
# Réglages unifiés et cache des recherches
SETTINGS_FILE = CONFIG_DIR / 'settings.json'
CACHE_FILE = CONFIG_DIR / 'cache.json'
