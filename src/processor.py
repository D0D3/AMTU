"""Scan, groupement par album, recherche parallèle et écriture."""
import csv
import logging
import threading
from urllib.parse import quote, quote_plus
from concurrent.futures import ThreadPoolExecutor, as_completed
from dataclasses import asdict
from pathlib import Path

from matching import (CONFIDENT, THRESHOLD, normalize, primary_artist, search_title,
                      strip_release_suffix)
from models import TrackMetadata
from services.base import AlbumQuery, ServiceUnavailable
from tagging import clean_file, read_tags, update_tags

logger = logging.getLogger(__name__)

WORKERS = 3
UNSTABLE_AFTER = 3     # échecs consécutifs avant de passer un service en second
SAVE_EVERY = 10        # albums entre deux enregistrements du cache
VARIOUS = {'various artists', 'various', 'va', 'artistes variés', 'multi-artistes'}
ERROR_FIELDS = ['file', 'title', 'artist', 'album', 'error']
NOT_FOUND_FIELDS = ['file', 'title', 'artist', 'album', 'reason', 'beatport', 'spotify']


def group_by_album(tags):
    """Clé = (artiste de l'album, album, dossier) : pas de fusion entre homonymes."""
    groups = {}
    for tag in tags:
        key = (normalize(tag.album_artist), normalize(tag.album), str(tag.path.parent))
        groups.setdefault(key, []).append(tag)
    return list(groups.values())


def album_query(files):
    first = next((f for f in files if f.title and f.artist), None)
    if not first:
        return None
    artist = first.album_artist
    if not artist or artist.lower() in VARIOUS:
        artist = first.artist
    return AlbumQuery(artist=artist, album=strip_release_suffix(first.album),
                      title=first.title, isrc=first.isrc)


def beatport_url(artist: str, name: str) -> str:
    """Page de recherche Beatport (pas d'API publique)."""
    terms = f"{primary_artist(artist)} {search_title(name)}".strip()
    return f"https://www.beatport.com/search?q={quote_plus(terms)}"


def spotify_url(artist: str, title: str) -> str:
    """Recherche du morceau dans Spotify (sans API ni compte développeur)."""
    terms = f"{primary_artist(artist)} {search_title(title)}".strip()
    return f"https://open.spotify.com/search/{quote(terms, safe='')}"


class Lookup:
    """Interroge les services activés, avec cache."""

    def __init__(self, services, cache, report, t):
        self.services = {s.key: s for s in services}
        self.cache, self.report, self.t = cache, report, t
        self.failed = set()
        self.streak = {}
        self.failed_queries = set()     # recherches interrompues par une panne
        self._lock = threading.Lock()

    def _call(self, service, kind, query_key, function):
        """Appel mis en cache. Une erreur n'est jamais mise en cache."""
        if service.key in self.failed:
            return None
        key = '|'.join([service.key, kind, *map(normalize, query_key)])
        cached = self.cache.get(key)
        if isinstance(cached, (dict, type(None))):
            if isinstance(cached, dict):
                return TrackMetadata(**cached)
            return cached
        try:
            result = function()
        except ServiceUnavailable as error:
            with self._lock:
                first_time = service.key not in self.failed
                self.failed.add(service.key)
            if first_time:
                self.report(None, self.t('processor.service.stopped', service.name, error))
            return None
        except Exception as error:
            logger.warning("%s : %s", service.name, error)
            with self._lock:
                self.streak[service.key] = self.streak.get(service.key, 0) + 1
                self.failed_queries.add(query_key[-3:])     # (artiste, album, titre)
            if '503' in str(error):
                self.report(None, self.t('processor.service.busy', service.name))
            else:
                self.report(None, self.t('processor.service.error', service.name, error))
            return None
        with self._lock:
            self.streak[service.key] = 0
        self.cache.set(key, asdict(result) if isinstance(result, TrackMetadata) else result)
        return result

    def find(self, query: AlbumQuery, cancel: threading.Event):
        query_key = (query.artist, query.album, query.title)
        best = None
        # un service instable passe après les autres
        for key in sorted(('musicbrainz', 'discogs'),
                          key=lambda k: self.streak.get(k, 0) >= UNSTABLE_AFTER):
            service = self.services.get(key)
            if not service or cancel.is_set():
                continue
            result = self._call(service, 'search', query_key, lambda: service.search(query))
            if result and (not best or result.confidence > best.confidence):
                best = result
            if best and best.confidence >= CONFIDENT:
                return best
        if best and best.confidence >= THRESHOLD:
            return best
        # iTunes : label approximatif (mention ℗), seulement si les autres échouent
        itunes = self.services.get('itunes')
        if itunes and not cancel.is_set():
            result = self._call(itunes, 'search', query_key, lambda: itunes.search(query))
            if result and result.confidence >= THRESHOLD:
                return result
        # Dernier recours : le code ISRC présent dans le fichier
        musicbrainz = self.services.get('musicbrainz')
        if query.isrc and musicbrainz and not cancel.is_set():
            return self._call(musicbrainz, 'isrc', (query.isrc, *query_key),
                              lambda: musicbrainz.by_isrc(query.isrc, query))
        return None


class Processor:
    def __init__(self, services, cache, genres, t, report, logs_dir: Path,
                 keep_existing: bool = True, on_result=None):
        self.on_result = on_result or (lambda row: None)
        self.keep_existing = keep_existing
        self.updated_paths, self.cleaned = set(), 0
        self.cache, self.genres, self.t, self.report = cache, genres, t, report
        self.lookup = Lookup(services, cache, report, t)
        self.logs_dir = Path(logs_dir)
        self.cancel_event = threading.Event()
        self.error_records, self.not_found_records = [], []
        self.total = self.done = 0
        self.found = {'label': set(), 'catalog': set(), 'genre': set()}
        self.sources = set()

    def cancel(self):
        self.cancel_event.set()

    def _record(self, records, tag, field, message):
        records.append({'file': str(tag.path), 'title': tag.title, 'artist': tag.artist,
                        'album': tag.album, field: message})

    def scan(self, directory: Path):
        tags = []
        for path in sorted(directory.rglob('*')):
            if path.suffix.lower() != '.mp3' or path.name.startswith('.') or not path.is_file():
                continue
            if self.cancel_event.is_set():
                break
            try:
                tags.append(read_tags(path))
            except Exception as error:
                self.error_records.append({'file': str(path), 'title': '', 'artist': '',
                                           'album': '', 'error': str(error)})
        return tags

    @property
    def updated(self):
        return len(self.updated_paths)

    def _apply_rules(self, tags):
        """Indépendant de la recherche : s'applique même sans résultat."""
        for tag in tags:
            if self.cancel_event.is_set():
                return
            try:
                changes = clean_file(tag.path, self.genres)
            except Exception as error:
                self._record(self.error_records, tag, 'error', str(error))
                continue
            if 'album' in changes:
                tag.album = changes['album']
                self.cleaned += 1
            if 'genre' in changes:
                tag.genre = changes['genre']
                self.found['genre'].add(changes['genre'])
            if changes:
                self.updated_paths.add(tag.path)

    def run(self, directory: Path):
        self.report(None, self.t('processor.analysis.file_grouping'))
        tags = self.scan(directory)
        if not tags:
            self.report(None, self.t('folder.status.no_mp3'))
            self._finish()
            return
        self.total = len(tags)
        self.report(0, self.t('processor.progress.start', self.total))

        self._apply_rules(tags)

        jobs = []
        for files in group_by_album(tags):
            query = album_query(files) if files[0].album else None
            if self.keep_existing and all(f.complete for f in files):
                self._publish(files, 'complete')
                for tag in files:
                    self._advance(f"{tag.path.name} : {self.t('processor.analysis.already_complete')}")
            elif query:
                jobs.append((files, query))
            else:
                self._skip(files, self.t('processor.analysis.metadata_missing'))

        try:
            deferred = self._search(jobs, retry_later=True)
            if deferred and not self.cancel_event.is_set():
                self.report(None, self.t('processor.progress.retry', len(deferred)))
                self._search(deferred, retry_later=False)
        finally:
            self._finish()

    def _search(self, jobs, retry_later: bool):
        """Recherche et applique. Retourne les albums à réessayer après une panne."""
        deferred = []
        pool = ThreadPoolExecutor(max_workers=WORKERS)
        try:
            futures = {pool.submit(self.lookup.find, query, self.cancel_event): (files, query)
                       for files, query in jobs}
            for count, future in enumerate(as_completed(futures), 1):
                if count % SAVE_EVERY == 0:
                    self.cache.save()
                if self.cancel_event.is_set():
                    break
                files, query = futures[future]
                try:
                    metadata = future.result()
                    key = (query.artist, query.album, query.title)
                    if retry_later and not metadata and key in self.lookup.failed_queries:
                        deferred.append((files, query))
                        continue
                    self._apply(files, query, metadata)
                except Exception as error:
                    logger.exception("Album %s", query.album)
                    for tag in files:
                        self._record(self.error_records, tag, 'error', str(error))
                    self.report(None, f"❌ {query.album} : {error}")
        finally:
            pool.shutdown(wait=True, cancel_futures=True)
        return deferred

    def _publish(self, files, status, label='', genre='', source='', catalog=''):
        """Ligne de résultat d'un album pour l'interface."""
        first = files[0]
        artist = first.album_artist
        if not artist or artist.lower() in VARIOUS:
            artist = first.artist
        self.on_result({
            'artist': artist, 'album': first.album, 'title': first.title, 'status': status,
            'catalog': catalog or first.catalog, 'track_artist': first.artist,
            'files': [str(f.path) for f in files],
            'label': label or first.label, 'genre': genre or first.genre, 'source': source,
            'beatport': beatport_url(artist, first.album or first.title),
            'spotify': spotify_url(first.artist, first.title or first.album)})

    def _advance(self, message):
        self.done += 1
        self.report(self.done / self.total * 100, f"[{self.done}/{self.total}] {message}")

    def _skip(self, files, reason):
        # sans nom d'album, les fichiers ne forment pas un album : une ligne chacun
        for group in ([files] if files[0].album else [[tag] for tag in files]):
            self._publish(group, 'missing')
        first = files[0]
        url = beatport_url(first.album_artist if first.album_artist.lower() not in VARIOUS
                           and first.album_artist else first.artist, first.album or first.title)
        self.report(None, f"    🔎 Beatport : {url}")
        self.report(None, f"    🎧 Spotify : {spotify_url(first.artist, first.title or first.album)}")
        for tag in files:
            self._record(self.not_found_records, tag, 'reason', reason)
            self.not_found_records[-1].update(
                beatport=url, spotify=spotify_url(tag.artist, tag.title or tag.album))
            self._advance(f"{tag.path.name} : {reason}")

    def _apply(self, files, query, metadata):
        self.report(None, self.t('processor.progress.processing_album', query.album))
        if not metadata:
            self._skip(files, self.t('processor.analysis.no_results'))
            return
        self.report(None, self.t('processor.analysis.best_match', metadata.source, metadata.confidence))
        self.report(None, self.t('processor.analysis.label_info', metadata.label))
        same_artist = len({normalize(primary_artist(f.artist)) for f in files}) == 1
        written, failed = {}, False
        for tag in files:
            if self.cancel_event.is_set():
                break
            try:
                changes = update_tags(tag.path, metadata, self.genres, fill_album_artist=same_artist,
                                      keep_existing=self.keep_existing)
            except Exception as error:
                failed = True
                self._record(self.error_records, tag, 'error', str(error))
                self._advance(f"❌ {tag.path.name} : {error}")
                continue
            if tag is files[0]:
                written = changes
            if changes:
                self.updated_paths.add(tag.path)
                self.sources.add(metadata.source)
                for field, values in self.found.items():
                    if field in changes:
                        values.add(changes[field])
            self._advance(tag.path.name)
        self._publish(files, 'error' if failed else 'found', written.get('label', ''),
                      written.get('genre', ''), metadata.source, written.get('catalog', ''))

    def _finish(self):
        self.cache.save()
        self.write_logs(self.logs_dir)

    def write_logs(self, directory: Path, suffix: str = ''):
        directory.mkdir(exist_ok=True)
        for name, fields, records in (('error_log', ERROR_FIELDS, self.error_records),
                                      ('not_found_log', NOT_FOUND_FIELDS, self.not_found_records)):
            with open(directory / f'{name}{suffix}.csv', 'w', newline='', encoding='utf-8') as file:
                writer = csv.DictWriter(file, fieldnames=fields)
                writer.writeheader()
                writer.writerows(records)

    def summary(self) -> str:
        t = self.t
        lines = ['', t('summary.title'),
                 t('summary.sources', ', '.join(sorted(self.sources)) or '-'),
                 t('summary.processed', self.done, self.total),
                 t('summary.updated', self.updated),
                 t('summary.singles', self.cleaned)]
        for field, values in self.found.items():
            if values:
                lines.append(t(f'summary.{field}'))
                lines += [f"    - {value}" for value in sorted(values)]
        lines += [t('summary.not_found', len(self.not_found_records)),
                  t('summary.errors', len(self.error_records))]
        return '\n'.join(lines)
