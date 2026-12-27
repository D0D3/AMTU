"""État et actions de l'interface web. Aucune dépendance à la fenêtre : testable seul.

La page interroge `get_state` régulièrement ; les threads de travail ne font que
remplir cet état. Les attributs commencent par « _ » pour ne pas être exposés à la page.
"""
import json
import logging
import os
import threading
import time
import webbrowser
from pathlib import Path
from urllib.parse import urlparse

from cache import Cache
import mapping_io
from config import GENRE_MAPPINGS_FILE
from genre_manager import GenreManager
from locale_manager import LocaleManager
from matching import normalize, primary_artist, release_kind, strip_release_suffix
from processor import UNSTABLE_AFTER, Processor, beatport_url, database_urls, spotify_url
from services.factory import build_service
from tagging import EDITABLE, edit_tags, read_tags
from worktable import WorkTable

logger = logging.getLogger(__name__)

SERVICES = ('musicbrainz', 'discogs', 'itunes')
ALLOWED_HOSTS = {'www.beatport.com', 'open.spotify.com', 'www.discogs.com', 'musicbrainz.org',
                 'music.apple.com'}
DISCOGS_KEYS = ('token', 'consumer_key', 'consumer_secret')
TEXT_KEYS = (
    'gui.app_title', 'gui.buttons.browse', 'gui.buttons.start_processing', 'gui.buttons.cancel',
    'gui.buttons.refresh', 'gui.buttons.show_log', 'gui.buttons.hide_log', 'gui.buttons.clear_log',
    'gui.buttons.export_logs', 'gui.options.keep_existing', 'gui.dropzone.hint', 'gui.status.waiting',
    'gui.results.artist', 'gui.results.album', 'gui.results.label', 'gui.results.genre',
    'gui.results.source', 'gui.results.catalog', 'gui.results.edit_hint', 'gui.results.save',
    'gui.results.discard', 'gui.results.alternative', 'gui.results.source_used', 'gui.results.source_checked',
    'gui.results.title', 'gui.results.status', 'gui.results.nocatalog',
    'gui.results.verified', 'gui.results.verified_count', 'gui.results.group', 'gui.results.tracks',
    'gui.results.single', 'gui.results.mixed_catalog', 'gui.results.partial_catalog',
    'gui.results.busy', 'gui.filter.all', 'gui.filter.busy', 'gui.filter.todo', 'gui.filter.waiting',
    'gui.filter.done', 'gui.filter.unverified', 'gui.results.track', 'gui.results.of', 'gui.results.editions',
    'gui.session.found', 'gui.session.resume', 'gui.session.new', 'gui.session.confirm',
    'gui.results.missing', 'gui.results.complete', 'gui.results.error',
    'gui.state.ok', 'gui.state.problem', 'gui.state.off', 'gui.state.testing',
    'gui.view.sidebar', 'gui.view.table', 'gui.layout.active_services', 'gui.buttons.edit_genres',
    'gui.stats.updated', 'gui.stats.missing', 'gui.stats.errors',
    'gui.genre_editor.title', 'gui.genre_editor.tabs.genres', 'gui.genre_editor.tabs.labels',
    'gui.genre_editor.tabs.artists', 'gui.genre_editor.buttons.add', 'gui.genre_editor.buttons.delete',
    'gui.genre_editor.buttons.expand',
    'gui.genre_editor.buttons.save', 'gui.genre_editor.buttons.close',
    'gui.genre_editor.columns.source_genre', 'gui.genre_editor.columns.mapped_genre',
    'gui.genre_editor.buttons.import', 'gui.genre_editor.buttons.export_json',
    'gui.genre_editor.buttons.export_xml', 'gui.genre_editor.all_tabs',
    'gui.genre_editor.saved', 'gui.help.title', 'gui.help.close', 'gui.buttons.settings', 'gui.buttons.load_keys', 'gui.settings.title',
    'gui.settings.show_secret', 'gui.settings.hide_secret',
    'gui.settings.test', 'gui.settings.testing', 'gui.settings.ok', 'gui.settings.links.discogs',
    'gui.settings.links.musicbrainz', 'gui.settings.musicbrainz_note', 'gui.settings.contact',
    'gui.settings.contact_help')
SECTIONS = mapping_io.SECTIONS
HELP_SECTIONS = ('folder', 'services', 'run', 'tags', 'results', 'genres', 'log')
# ce qui identifie le contenu d'un fichier : s'il change ailleurs, la ligne est à revoir
SIGNATURE = ('artist', 'title', 'album', 'label', 'catalog', 'genre')
KEPT = (*SIGNATURE, 'status', 'sources', 'verified', 'manual', 'single')


class Controller:
    def __init__(self, settings, locales_dir: Path, cache_file: Path, logs_dir: Path,
                 builder=build_service, choose_folder=None, apply_theme=None,
                 genres_file: Path = GENRE_MAPPINGS_FILE, choose_file=None, work_file=None,
                 choose_mapping=None):
        self._work = WorkTable(work_file)
        self._resume = self._work.session()      # proposé à l'ouverture
        if self._resume and not os.path.isdir(self._resume['directory']):
            self._resume = None
        self._files = threading.RLock()          # fichiers et lignes du tableau
        self._choose_file = choose_file or (lambda: None)
        # sans argument : fichier à ouvrir ; avec un nom : où enregistrer
        self._choose_mapping = choose_mapping or (lambda save_as=None: None)
        self._genres_file = Path(genres_file)
        self._settings = settings
        self._locale = LocaleManager(str(locales_dir))
        self._locale.set_locale(settings.data['language'])
        self._cache_file, self._logs_dir = Path(cache_file), Path(logs_dir)
        self._builder = builder
        self._choose_folder = choose_folder or (lambda: None)
        self._apply_theme = apply_theme or (lambda theme: None)
        self._lock = threading.Lock()
        self._ready = {}
        self._states = {n: 'testing' if settings.data['services'][n] else 'off' for n in SERVICES}
        self._connecting = False
        self._processing = False
        self._processor = None
        self._directory = ''
        self._status = ''
        self._percent = 0.0
        self._log, self._results = [], []
        self._paths = []             # fichier de chaque ligne, jamais envoyé à la page
        self._index = {}             # fichier -> numéro de ligne
        self._revision = 0
        self._log_base = self._run = 0

    def _t(self, key, *args):
        return self._locale.get_text(key, None, *args)

    def _say(self, message):
        self._log.append(message)

    # --- lecture ---------------------------------------------------------
    def get_texts(self):
        return {key: self._t(key) for key in TEXT_KEYS}

    def get_help(self):
        return [[self._t(f'gui.help.sections.{name}.{part}') for part in ('title', 'text')]
                for name in HELP_SECTIONS]

    def get_state(self, log_from=0, seen=''):
        processor = self._processor
        if processor and self._processing:
            self._reflect_outages(processor)
        start = max(0, int(log_from) - self._log_base)
        lines = self._log[start:]
        return {
            'states': dict(self._states), 'connecting': self._connecting,
            'processing': self._processing, 'directory': self._directory,
            'status': self._status, 'percent': self._percent,
            # le tableau n'est renvoyé que s'il a changé
            'results': None if seen == f'{self._run}:{self._revision}' else list(self._results),
            'run': self._run, 'revision': self._revision,
            'log': lines, 'log_next': self._log_base + start + len(lines),
            'log_base': self._log_base,
            'resume': self._resume,
            'keep_existing': self._settings.data['keep_existing'],
            'theme': self._settings.data['theme'],
            'view': self._settings.data['view'],
            'language': self._settings.data['language'],
            'stats': {
                'updated': processor.updated if processor else 0,
                'missing': len(processor.not_found_records) if processor else 0,
                'errors': len(processor.error_records) if processor else 0,
            },
        }

    # --- services --------------------------------------------------------
    def _begin_connect(self, names) -> bool:
        with self._lock:
            if self._connecting or self._processing or not names:
                return False
            self._connecting = True
        for name in names:
            self._states[name] = 'testing'
        return True

    def _connect(self, names):
        try:
            self._say(self._t('api.initialization.start'))
            for name in names:
                service, state = None, 'ok'
                try:
                    service = self._builder(name, dict(self._settings.data.get(name, {})))
                    service.test()
                except Exception as error:
                    state = 'problem'
                    self._say(self._t(f'api.initialization.error.{name}', error))
                    if name != 'musicbrainz':   # sans clé : une panne passagère ne l'exclut pas
                        service = None
                if service:
                    self._ready[name] = service
                else:
                    self._ready.pop(name, None)
                self._states[name] = state
        finally:
            self._connecting = False

    def _start_connect(self, names):
        if self._begin_connect(names):
            threading.Thread(target=self._connect, args=(names,), daemon=True).start()

    def refresh(self):
        self._start_connect([n for n in SERVICES if self._settings.data['services'][n]])

    def toggle_service(self, name):
        if name not in SERVICES or self._connecting or self._processing:
            return
        enable = self._states[name] == 'off'
        self._settings.data['services'][name] = enable
        self._settings.save()
        if enable:
            self._start_connect([name])
        else:
            self._ready.pop(name, None)
            self._states[name] = 'off'

    def _reflect_outages(self, processor):
        lookup = processor.lookup
        for name in list(self._ready):
            if name in lookup.failed or lookup.streak.get(name, 0) >= UNSTABLE_AFTER:
                self._states[name] = 'problem'
            elif name in lookup.streak:
                self._states[name] = 'ok'

    # --- options ---------------------------------------------------------
    def set_keep_existing(self, value):
        self._settings.data['keep_existing'] = bool(value)
        self._settings.save()

    def set_view(self, view):
        if view in ('table', 'sidebar'):
            self._settings.data['view'] = view
            self._settings.save()

    def get_languages(self):
        return self._locale.get_available_locales()

    def set_language(self, code):
        if self._locale.set_locale(code):
            self._settings.data['language'] = code
            self._settings.save()
            if not self._processing:
                self._status = ''

    # --- clés d'API ------------------------------------------------------
    def get_settings(self):
        return {'discogs': dict(self._settings.data['discogs']),
                'musicbrainz': dict(self._settings.data['musicbrainz'])}

    @staticmethod
    def _musicbrainz_keys(data) -> dict:
        data = data if isinstance(data, dict) else {}
        return {'contact': str(data.get('contact', '')).strip()}

    @staticmethod
    def _discogs_keys(data) -> dict:
        data = data if isinstance(data, dict) else {}
        return {key: str(data.get(key, '')).strip() for key in DISCOGS_KEYS}

    def test_service(self, name, keys=None):
        """Teste les clés saisies, sans les enregistrer. Retourne l'erreur, ou ''."""
        if name not in SERVICES:
            return name
        try:
            clean = {'discogs': self._discogs_keys, 'musicbrainz': self._musicbrainz_keys}.get(name)
            self._builder(name, clean(keys) if clean else {}).test()
            return ''
        except Exception as error:
            return str(error)

    def save_settings(self, data):
        """Enregistre les clés et reconnecte les services. Retourne l'erreur, ou ''."""
        if self._processing or self._connecting:
            return self._t('gui.settings.busy')
        try:
            self._settings.data['discogs'] = self._discogs_keys(data.get('discogs'))
            if 'musicbrainz' in data:
                self._settings.data['musicbrainz'] = self._musicbrainz_keys(data['musicbrainz'])
            self._settings.save()
        except (OSError, AttributeError) as error:
            return self._t('messages.error.config_save', error)
        self.refresh()
        return ''

    def load_keys_file(self):
        """Lit un fichier de clés pour remplir les champs (sans enregistrer)."""
        path = self._choose_file()
        if not path:
            return {}
        try:
            loaded = json.loads(Path(path).read_text(encoding='utf-8'))
            found = self._discogs_keys(loaded.get('discogs'))
            return {'discogs': {k: v for k, v in found.items() if v}}
        except (OSError, ValueError, AttributeError) as error:
            return {'error': str(error)}

    # --- règles de genres ------------------------------------------------
    def _read_genres(self) -> dict:
        try:
            return json.loads(self._genres_file.read_text(encoding='utf-8'))
        except FileNotFoundError:
            return {}

    def get_genres(self):
        try:
            data = self._read_genres()
            return {'rules': {s: list(map(list, data.get(s, {}).items())) for s in SECTIONS}}
        except (OSError, ValueError, AttributeError) as error:
            return {'error': str(error)}

    def _clean_rules(self, rules) -> dict:
        """{section: {source: genre}}, ou ValueError avec le message à afficher."""
        clean = {}
        for section in SECTIONS:
            mapping = clean[section] = {}
            for source, mapped in rules[section]:
                source, mapped = str(source).strip().lower(), str(mapped).strip()
                if not source and not mapped:
                    continue
                if not source or not mapped:
                    raise ValueError(self._t('gui.genre_editor.incomplete', source or mapped))
                if source in mapping:
                    raise ValueError(self._t('gui.genre_editor.duplicate', source))
                mapping[source] = mapped
        return clean

    def save_genres(self, rules):
        """Enregistre les trois tableaux. Retourne un message d'erreur, ou ''."""
        try:
            data = self._read_genres()      # un fichier illisible n'est pas écrasé
            data.update(self._clean_rules(rules))
            temporary = self._genres_file.with_suffix('.tmp')
            temporary.write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding='utf-8')
            os.replace(temporary, self._genres_file)
            return ''
        except (OSError, ValueError, KeyError, TypeError, AttributeError) as error:
            return str(error)

    def export_genres(self, rules, fmt):
        """Écrit les trois tableaux affichés dans un fichier. Retourne le message à afficher."""
        if fmt not in mapping_io.FORMATS:
            return fmt
        try:
            clean = self._clean_rules(rules)
            path = self._choose_mapping(f'amtu-mapping.{fmt}')
            if not path:
                return ''
            Path(path).write_text(mapping_io.dumps(clean, fmt), encoding='utf-8')
            return self._t('gui.genre_editor.exported', sum(map(len, clean.values())), path)
        except (OSError, ValueError, KeyError, TypeError) as error:
            return str(error)

    def import_genres(self, rules):
        """Ajoute les règles d'un fichier à celles affichées, sans rien enregistrer.

        À source identique, le fichier l'emporte. Aucune règle n'est supprimée.
        """
        path = self._choose_mapping()
        if not path:
            return {}
        try:
            imported = self._clean_rules(mapping_io.loads(Path(path).read_bytes()))
        except (OSError, ValueError) as error:
            return {'error': self._t('gui.genre_editor.import_failed', error)}
        merged, added, replaced = {}, 0, 0
        for section in SECTIONS:
            rows = merged[section] = [list(rule) for rule in rules[section]]
            known = {str(rule[0]).strip().lower(): rule for rule in rows}
            for source, mapped in imported[section].items():
                if source not in known:
                    rows.append([source, mapped])
                    added += 1
                elif str(known[source][1]).strip() != mapped:
                    known[source][1] = mapped
                    replaced += 1
        return {'rules': merged, 'message': self._t('gui.genre_editor.imported', added, replaced)}

    def set_theme(self, theme):
        if theme in ('light', 'dark'):
            self._settings.data['theme'] = theme
            self._settings.save()
            self._apply_theme(theme)

    def open_url(self, url):
        parsed = urlparse(str(url))
        if parsed.scheme == 'https' and parsed.netloc in ALLOWED_HOSTS:
            webbrowser.open(url)

    # --- dossier et traitement -------------------------------------------
    def set_directory(self, path):
        path = str(path or '')
        if os.path.isfile(path) and path.lower().endswith('.mp3'):
            path = os.path.dirname(path)
        if not os.path.isdir(path):
            self._say(self._t('logs.folder.not_found'))
            return
        if not self._processing:
            self._directory = path
            self._resume = None
            self._work.set_directory(path)
            self._say(self._t('logs.folder.added', path))
            self._list_tracks()

    def browse(self):
        path = self._choose_folder()
        if path:
            self.set_directory(path)

    def clear(self):
        self._log_base += len(self._log)
        self._log = []
        if not self._processing:
            self._results, self._paths, self._index = [], [], {}
            self._status, self._percent, self._processor = '', 0.0, None
            self._run += 1

    def export_logs(self):
        """Journal complet, plus les CSV d'erreurs et de non trouvés du dernier traitement."""
        stamp = time.strftime("%Y%m%d_%H%M%S")
        try:
            self._logs_dir.mkdir(exist_ok=True)
            (self._logs_dir / f"processing_log_{stamp}.txt").write_text(
                '\n'.join(self._log) + '\n', encoding='utf-8')
            if self._processor and not self._processing:
                self._processor.write_logs(self._logs_dir, f"_{stamp}")
            self._say(f"{self._t('logs.export.success')} : {self._logs_dir}")
        except OSError as error:
            self._say(self._t('logs.export.error.message', error))

    def cancel(self):
        if self._processor and self._processing:
            self._processor.cancel()
            self._say(self._t('logs.processing.cancel'))

    def start(self):
        with self._lock:
            if self._processing or self._connecting or not self._directory:
                return
            if not self._ready:
                self._say(self._t('messages.error.initialize_first'))
                return
            self._processing = True
        self._status, self._percent, self._processor = '', 0.0, None
        self._list_tracks()
        threading.Thread(target=self._process, daemon=True).start()

    def _list_tracks(self):
        """Tous les titres du dossier, avec ce que la table de travail en sait."""
        rows, paths = [], []
        for path in sorted(Path(self._directory).rglob('*')):
            if path.suffix.lower() != '.mp3' or path.name.startswith('.') or not path.is_file():
                continue
            try:
                tag = read_tags(path)
                fields = {'artist': tag.artist, 'title': tag.title or path.stem, 'album': tag.album,
                          'label': tag.label, 'catalog': tag.catalog, 'genre': tag.genre,
                          'album_artist': tag.album_artist, 'track': tag.track, 'disc': tag.disc,
                          'status': 'pending'}
            except Exception:
                fields = {'artist': '', 'title': path.name, 'album': '', 'label': '',
                          'catalog': '', 'genre': '', 'album_artist': '', 'track': '', 'disc': '',
                          'status': 'error'}
            row = {'id': len(rows), 'sources': [], 'verified': False, 'manual': [],
                   'single': release_kind(fields['album']) == 'single', **fields}
            saved = self._work.get(str(path))
            if saved and all(saved.get(name) == row[name] for name in SIGNATURE):
                row.update({name: saved[name] for name in KEPT if name in saved})
            rows.append(self._with_links(row))
            paths.append(str(path))
            self._store(str(path), row)
        with self._files:
            self._results, self._paths = rows, paths
            self._index = {path: number for number, path in enumerate(paths)}
            self._run += 1

    def _store(self, path, row):
        self._work.put(path, {name: row[name] for name in KEPT})

    @staticmethod
    def _with_links(row):
        row['beatport'] = beatport_url(row['artist'], row['album'] or row['title'])
        row['spotify'] = spotify_url(row['artist'], row['title'] or row['album'])
        row.update(database_urls(row['artist'], row['album'] or row['title']))
        # « X » et « X - Single » du même artiste vont ensemble
        album = normalize(strip_release_suffix(row['album']))
        artist = normalize(row['album_artist'] or primary_artist(row['artist']))
        row['group'] = f'{artist}|{album}' if album else ''
        return row

    def _update_row(self, path, fields):
        with self._files:
            number = self._index.get(path)
            if number is None:
                return
            old = self._results[number]
            row = {**old, 'busy': False, **fields}
            # titre déjà complet : la recherche précédente reste la source
            if not fields['sources'] and all(old[n] == row[n] for n in SIGNATURE):
                row['sources'] = old['sources']
            row['single'] = old['single'] or release_kind(row['album']) == 'single'
            self._results[number] = self._with_links(row)
            self._store(path, row)
            self._revision += 1

    def _set_busy(self, paths, busy):
        """Repère les titres en cours de recherche (jamais enregistré)."""
        with self._files:
            for path in paths:
                number = self._index.get(path)
                if number is not None and not (busy and self._results[number]['verified']):
                    self._results[number] = {**self._results[number], 'busy': busy}
            self._revision += 1

    def _guard(self, path):
        """Pour le traitement : champs saisis à la main, ou None si la ligne est vérifiée."""
        number = self._index.get(path)
        if number is None:
            return ()
        row = self._results[number]
        return None if row['verified'] else tuple(row['manual'])

    # --- session ---------------------------------------------------------
    def resume_session(self):
        if self._resume:
            self.set_directory(self._resume['directory'])

    def new_session(self):
        """Vide la table de travail. Les fichiers MP3 ne sont pas modifiés."""
        with self._lock:
            if self._processing:
                return
            self._work.clear()
            self._resume, self._directory = None, ''
            self.clear()

    # --- modifications faites dans le tableau ----------------------------
    def set_verified(self, ids, value, run):
        with self._files:
            if run != self._run:
                return
            for number in ids:
                if isinstance(number, int) and 0 <= number < len(self._results):
                    row = {**self._results[number], 'verified': bool(value)}
                    self._results[number] = row
                    self._store(self._paths[number], row)
            self._revision += 1

    def save_edits(self, edits, run):
        """edits = {id de ligne: {champ: valeur}}. Retourne les lignes enregistrées."""
        saved, errors = [], []
        with self._files:
            if run != self._run:
                return {'saved': [], 'error': self._t('gui.settings.busy')}
            for key, fields in (edits or {}).items():
                try:
                    number = int(key)
                    if number < 0:
                        raise IndexError(key)
                    row, path = dict(self._results[number]), self._paths[number]
                    changes = {name: str(value).strip() for name, value in fields.items()
                               if name in EDITABLE or name == 'artist'}
                    required = ('artist', 'title', 'album')
                    if any(n in changes and not changes[n] for n in required):
                        raise ValueError(self._t('gui.results.required'))
                    written = edit_tags(Path(path), changes, row['artist'])
                    if 'album' in written:          # « - Single » retiré
                        changes['album'] = written['album']
                except Exception as error:
                    logger.exception("Modification de la ligne %s", key)
                    errors.append(str(error))
                    self._say(f"❌ {error}")
                    continue
                row.update(changes)
                row['manual'] = sorted({*row['manual'], *changes})
                # une valeur saisie à la main ne vient plus du service
                row['sources'] = [{**s, 'fields': [f for f in s['fields'] if f not in changes]}
                                  for s in row['sources']]
                if row['catalog'] and row['status'] != 'pending':
                    row['status'] = 'complete'
                self._results[number] = self._with_links(row)
                self._store(path, row)
                saved.append(key)
                self._say(self._t('gui.results.saved', row['title'], 1))
            self._revision += 1
        return {'saved': saved, 'error': ' · '.join(errors)}

    def _progress(self, value, message):
        if value is not None:
            self._percent, self._status = value, message
        self._say(message)

    def _process(self):
        started = time.monotonic()
        try:
            genres = GenreManager()
            self._say(self._t('processor.genres.loaded' if genres.load_custom_mappings(self._genres_file)
                              else 'processor.genres.failed'))
            services = [self._ready[n] for n in SERVICES if n in self._ready]
            processor = self._processor = Processor(
                services, Cache(self._cache_file), genres, self._t, self._progress, self._logs_dir,
                keep_existing=self._settings.data['keep_existing'], on_track=self._update_row,
                guard=self._guard, file_lock=self._files,
                on_busy=self._set_busy)
            processor.run(Path(self._directory))
            self._reflect_outages(processor)
            self._say(processor.summary())
            self._say(self._t('summary.duration', time.monotonic() - started))
            done = 'processor.progress.canceled' if processor.cancel_event.is_set() \
                else 'gui.status.processing_complete'
            self._status = self._t(done)
            missing, errors = len(processor.not_found_records), len(processor.error_records)
            if missing or errors:
                self._status += " · " + self._t('gui.status.details', missing, errors)
        except Exception as error:
            logger.exception("Traitement interrompu")
            self._status = self._t('messages.error.critical', error)
            self._say(self._status)
        finally:
            self._set_busy(list(self._paths), False)     # annulation ou panne
            self._processing = False
