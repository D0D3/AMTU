"""Scan, groupement par album, recherche parallèle et écriture."""
import csv
import logging
import threading
from urllib.parse import quote, quote_plus
from concurrent.futures import ThreadPoolExecutor, as_completed
from dataclasses import asdict, replace
from pathlib import Path

from matching import (CONFIDENT, THRESHOLD, normalize, primary_artist, same_label,
                      release_kind, same_release, search_title,
                      strip_release_suffix)
from cache import MISS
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
                      title=first.title, isrc=first.isrc, label=first.label,
                      kind=release_kind(first.album, first.title, len(files)))


def beatport_url(artist: str, name: str) -> str:
    """Page de recherche Beatport (pas d'API publique)."""
    terms = f"{primary_artist(artist)} {search_title(name)}".strip()
    return f"https://www.beatport.com/search?q={quote_plus(terms)}"


def spotify_url(artist: str, title: str) -> str:
    """Recherche du morceau dans Spotify (sans API ni compte développeur)."""
    terms = f"{primary_artist(artist)} {search_title(title)}".strip()
    return f"https://open.spotify.com/search/{quote(terms, safe='')}"


def database_urls(artist: str, album: str) -> dict:
    """Recherches de la sortie, pour vérifier soi-même son numéro de catalogue."""
    artist, album = primary_artist(artist), search_title(album)
    plain = lambda text: text.replace('\\', ' ').replace('"', ' ')
    lucene = f'release:"{plain(album)}" AND artist:"{plain(artist)}"'
    terms = quote_plus(f"{artist} {album}".strip())
    return {'musicbrainz': f"https://musicbrainz.org/search?type=release&method=advanced&query={quote_plus(lucene)}",
            'discogs': f"https://www.discogs.com/search/?type=release&q={terms}",
            'itunes': f"https://music.apple.com/search?term={quote(f'{artist} {album}'.strip(), safe='')}"}


def combine(first, second, file_label: str):
    """Garde le meilleur des deux résultats et le complète si le label concorde."""
    def rank(m):
        return (m.confidence >= THRESHOLD, same_label(m.label, file_label), m.confidence)
    best, other = (second, first) if rank(second) > rank(first) else (first, second)
    if other.confidence >= THRESHOLD and same_label(best.label, other.label):
        for name, attribute in (('catalog', 'catalog_number'), ('genre', 'genre')):
            if not getattr(best, attribute) and getattr(other, attribute):
                setattr(best, attribute, getattr(other, attribute))
                best.origins = {**best.origins,
                                name: other.origins.get(name, [other.source, other.url])}
    return best


def check_catalog(found, query):
    """Écarte le numéro de catalogue d'une autre sortie (album au lieu du single...)."""
    if found.catalog_number and not same_release(found.album, found.release_type,
                                                 query.album, query.kind):
        found.catalog_number = None
    return found


BATCH_SIZE = 10     # sorties demandées à MusicBrainz en une seule requête


def used_sources(metadata, changes, genres):
    """Fiches retenues pour un titre et, pour chacune, les champs réellement repris."""
    main = [metadata.source, metadata.url]
    sources = {metadata.source: {'name': metadata.source, 'url': metadata.url, 'fields': []}}
    for name in ('label', 'catalog', 'genre'):
        if name not in changes:
            continue
        if name == 'genre':     # un genre issu de tes règles ne vient pas du service
            found = metadata.genre or ''
            if not found or changes[name] != genres.custom['genres'].get(found.lower(), found):
                continue
        service, url = metadata.origins.get(name, main)
        sources.setdefault(service, {'name': service, 'url': url, 'fields': []})['fields'].append(name)
    return list(sources.values())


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

    def prefetch(self, queries, cancel: threading.Event, started=lambda lot, busy: None):
        """Demandes groupées : les réponses sûres vont dans le cache, le reste est
        cherché ensuite une sortie à la fois."""
        service = self.services.get('musicbrainz')
        if not hasattr(service, 'search_batch'):
            return
        waiting = {}
        for query in queries:
            key = '|'.join(['musicbrainz', 'search', *map(normalize, self._key(query))])
            if self.cache.get(key) is MISS:
                waiting[key] = query
        keys = list(waiting)
        for start in range(0, len(keys), BATCH_SIZE):
            if cancel.is_set():
                return
            lot = keys[start:start + BATCH_SIZE]
            asked = [waiting[key] for key in lot]
            started(asked, True)
            try:
                results = service.search_batch(asked)
            except Exception as error:
                logger.warning("MusicBrainz (groupé) : %s", error)
                self.report(None, self.t('processor.service.busy', service.name))
                continue
            finally:
                started(asked, False)
            found = [(key, result) for key, result in zip(lot, results) if result]
            for key, result in found:
                self.cache.set(key, asdict(result))
            self.report(None, self.t('processor.service.batch', service.name, len(lot), len(found)))

    def find(self, query: AlbumQuery, cancel: threading.Event):
        best = self._databases(query, None, cancel)
        if self._complete(best, query):
            return best
        # iTunes donne l'écriture exacte de la sortie et son label : on réinterroge avec
        itunes, hint = self.services.get('itunes'), None
        if itunes and not cancel.is_set():
            hint = self._call(itunes, 'search', self._key(query), lambda: itunes.search(query))
        if hint and hint.confidence >= CONFIDENT:
            refined = replace(query, artist=hint.artist, album=strip_release_suffix(hint.album),
                              label=query.label or hint.label or '')
            if self._key(refined) != self._key(query):
                best = self._databases(refined, best, cancel, wanted=query)
        # le code ISRC du fichier désigne précisément le morceau
        musicbrainz = self.services.get('musicbrainz')
        if query.isrc and musicbrainz and not cancel.is_set() and not self._complete(best, query):
            found = self._call(musicbrainz, 'isrc', (query.isrc, *self._key(query)),
                               lambda: musicbrainz.by_isrc(query.isrc, query))
            if found:
                found = check_catalog(found, query)
                best = combine(best, found, query.label) if best else found
        if best and best.confidence >= THRESHOLD:
            return best
        # label d'iTunes (mention ℗, approximatif) : seulement faute de mieux
        return hint if hint and hint.confidence >= THRESHOLD else None

    @staticmethod
    def _key(query: AlbumQuery):
        """Le choix du résultat dépend aussi du label et du type de sortie."""
        extra = tuple(value for value in (query.kind, query.label) if value)
        return (*extra, query.artist, query.album, query.title)

    @staticmethod
    def _complete(found, query) -> bool:
        return bool(found and found.confidence >= CONFIDENT and found.catalog_number
                    and (not query.label or same_label(found.label, query.label)))

    def _databases(self, query, best, cancel, wanted=None):
        """MusicBrainz puis Discogs ; le catalogue est vérifié contre la sortie du fichier."""
        wanted = wanted or query
        # MusicBrainz d'abord, même surchargé : ses numéros de catalogue font référence
        for key in ('musicbrainz', 'discogs'):
            service = self.services.get(key)
            if not service or cancel.is_set():
                continue
            result = self._call(service, 'search', self._key(query), lambda: service.search(query))
            if result:
                result = check_catalog(result, wanted)
                best = combine(best, result, wanted.label) if best else result
            if self._complete(best, wanted):
                break
        return best


class Processor:
    def __init__(self, services, cache, genres, t, report, logs_dir: Path,
                 keep_existing: bool = True, on_track=None, guard=None, file_lock=None, on_busy=None):
        self.on_busy = on_busy or (lambda paths, busy: None)     # titres en cours
        # guard(chemin) : champs à ne pas toucher, ou None si la ligne est vérifiée
        self.guard = guard or (lambda path: ())
        self.file_lock = file_lock or threading.RLock()
        self.on_track = on_track or (lambda path, fields: None)
        self.keep_existing = keep_existing
        self.updated_paths, self.cleaned = set(), 0
        self.cache, self.genres, self.t, self.report = cache, genres, t, report
        self.lookup = Lookup(services, cache, report, t)
        for service in services:
            if hasattr(service, 'pauses'):
                service.on_wait = self._waiting(service.name)
        self.logs_dir = Path(logs_dir)
        self.cancel_event = threading.Event()
        self.error_records, self.not_found_records = [], []
        self.total = self.done = 0
        for service in services:
            if hasattr(service, 'pauses'):
                service.cancel = self.cancel_event
        self.found = {'label': set(), 'catalog': set(), 'genre': set()}
        self.sources = set()

    def cancel(self):
        self.cancel_event.set()

    def _waiting(self, name):
        def report(seconds):                # visible dans la barre d'état, pas seulement le journal
            percent = self.done / self.total * 100 if self.total else 0
            self.report(percent, self.t('processor.service.waiting', name, seconds))
        return report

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
                with self.file_lock:
                    protected = self.guard(str(tag.path))
                    if protected is None:
                        continue
                    changes = clean_file(tag.path, self.genres, protected)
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
            if all(self.guard(str(f.path)) is None for f in files):
                for tag in files:
                    self._advance(f"{tag.path.name} : ✔")
            elif self.keep_existing and all(f.complete for f in files):
                for tag in files:
                    self._publish(tag, 'complete')
                    self._advance(f"{tag.path.name} : {self.t('processor.analysis.already_complete')}")
            elif query:
                jobs.append((files, query))
            else:
                self._skip(files, self.t('processor.analysis.metadata_missing'))

        try:
            def batch(asked, busy):
                self.on_busy([str(f.path) for files, query in jobs if query in asked
                              for f in files], busy)
            self.lookup.prefetch([query for _, query in jobs], self.cancel_event, batch)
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
            def find(files, query):
                self.on_busy([str(f.path) for f in files], True)
                return self.lookup.find(query, self.cancel_event)
            futures = {pool.submit(find, files, query): (files, query) for files, query in jobs}
            for count, future in enumerate(as_completed(futures), 1):
                if count % SAVE_EVERY == 0:
                    self.cache.save()
                if self.cancel_event.is_set():
                    break
                files, query = futures[future]
                try:
                    metadata = future.result()
                    key = (query.artist, query.album, query.title)
                    # une panne a pu faire manquer le label ou seulement le catalogue
                    if (retry_later and key in self.lookup.failed_queries
                            and not (metadata and metadata.catalog_number)):
                        deferred.append((files, query))
                        self.on_busy([str(f.path) for f in files], False)
                        continue
                    self._apply(files, query, metadata)
                except Exception as error:
                    logger.exception("Album %s", query.album)
                    self.on_busy([str(f.path) for f in files], False)
                    for tag in files:
                        self._record(self.error_records, tag, 'error', str(error))
                    self.report(None, f"❌ {query.album} : {error}")
        finally:
            pool.shutdown(wait=True, cancel_futures=True)
        return deferred

    def _publish(self, tag, status, sources=()):
        """État final d'un titre, relu dans le fichier."""
        with self.file_lock:    # pas de saisie entre la relecture et l'affichage
            if self.guard(str(tag.path)) is not None:
                self._send(tag, status, sources)

    def _send(self, tag, status, sources):
        try:
            final = read_tags(tag.path)
        except Exception:
            final, status = tag, 'error'
        if status in ('found', 'missing') and final.catalog:
            status = 'found' if sources else 'complete'
        elif status == 'found':
            status = 'nocatalog'
        self.on_track(str(tag.path), {
            'artist': final.artist, 'title': final.title, 'album': final.album,
            'label': final.label, 'catalog': final.catalog, 'genre': final.genre,
            'album_artist': final.album_artist, 'track': final.track, 'disc': final.disc,
            'status': status, 'sources': list(sources)})

    def _advance(self, message):
        self.done += 1
        self.report(self.done / self.total * 100, f"[{self.done}/{self.total}] {message}")

    def _skip(self, files, reason):
        first = files[0]
        url = beatport_url(first.album_artist if first.album_artist.lower() not in VARIOUS
                           and first.album_artist else first.artist, first.album or first.title)
        self.report(None, f"    🔎 Beatport : {url}")
        self.report(None, f"    🎧 Spotify : {spotify_url(first.artist, first.title or first.album)}")
        for tag in files:
            self._record(self.not_found_records, tag, 'reason', reason)
            self.not_found_records[-1].update(
                beatport=url, spotify=spotify_url(tag.artist, tag.title or tag.album))
            self._publish(tag, 'missing')
            self._advance(f"{tag.path.name} : {reason}")

    def _apply(self, files, query, metadata):
        self.report(None, self.t('processor.progress.processing_album', query.album))
        if not metadata:
            self._skip(files, self.t('processor.analysis.no_results'))
            return
        self.report(None, self.t('processor.analysis.best_match', metadata.source, metadata.confidence))
        if metadata.url:
            self.report(None, f"    🔗 {metadata.url}")
        self.report(None, self.t('processor.analysis.label_info', metadata.label))
        same_artist = len({normalize(primary_artist(f.artist)) for f in files}) == 1
        for tag in files:
            if self.cancel_event.is_set():
                break
            try:
                with self.file_lock:
                    protected = self.guard(str(tag.path))
                    changes = {} if protected is None else update_tags(
                        tag.path, metadata, self.genres, fill_album_artist=same_artist,
                        keep_existing=self.keep_existing, protected=protected)
            except Exception as error:
                self._record(self.error_records, tag, 'error', str(error))
                self._publish(tag, 'error')
                self._advance(f"❌ {tag.path.name} : {error}")
                continue
            if 'album' in changes:
                self.cleaned += 1
            sources = used_sources(metadata, changes, self.genres)
            if changes:
                self.updated_paths.add(tag.path)
                self.sources.update(s['name'] for s in sources if s['fields'] or len(sources) == 1)
                for field, values in self.found.items():
                    if field in changes:
                        values.add(changes[field])
            self._publish(tag, 'found', sources)
            self._advance(tag.path.name)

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
