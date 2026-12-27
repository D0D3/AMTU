"""MusicBrainz (limite de 1 requête/seconde gérée par musicbrainzngs)."""
import logging
import re

import socket
import threading

import musicbrainzngs

from matching import CONFIDENT, THRESHOLD, confidence, primary_artist, search_title, same_release
from models import TrackMetadata
from services.base import AlbumQuery, pick_best

logging.getLogger('musicbrainzngs').setLevel(logging.WARNING)

# Par défaut la bibliothèque réessaie 8 fois les réponses 503, avec des attentes
# croissantes (près d'une minute). On borne à 5 essais (environ 11 secondes),
# espacés d'au moins 1 seconde comme le demande l'en-tête Retry-After.
# Arguments de _safe_read : body, max_retries, retry_delay_delta.
musicbrainzngs.musicbrainz._safe_read.__defaults__ = (None, 5, 1.1)


class MusicBrainzService:
    key, name = 'musicbrainz', 'MusicBrainz'
    PAUSES = (5, 10, 20, 40, 60)     # secondes d'attente quand le serveur est surchargé

    def __init__(self, client=musicbrainzngs, contact=''):
        self.client = client
        self.pauses, self.on_wait = self.PAUSES, None
        self.cancel = threading.Event()     # « Annuler » interrompt l'attente
        # en-tête HTTP : une seule ligne, sans les parenthèses qui encadrent le contact
        contact = ' '.join(re.sub(r'[()]', ' ', contact or '').split())
        contact = contact.encode('ascii', 'ignore').decode()
        client.set_useragent("AMTU", "1.1", contact or None)
        if client is musicbrainzngs:
            # la bibliothèque n'a pas de délai : une connexion muette bloquait le traitement
            socket.setdefaulttimeout(20)

    def _patient(self, function, *args, **kwargs):
        """MusicBrainz fait référence : mieux vaut attendre que s'en passer."""
        for pause in self.pauses:
            try:
                return function(*args, **kwargs)
            except musicbrainzngs.NetworkError:
                if self.on_wait:
                    self.on_wait(pause)
                if self.cancel.wait(pause):
                    raise
        return function(*args, **kwargs)

    def test(self) -> None:
        self.client.search_artists(artist="Noisia", limit=1)

    @staticmethod
    def _label(release: dict):
        for info in release.get('label-info-list', []):
            name = info.get('label', {}).get('name')
            if name and name != '[no label]':
                return name, info.get('catalog-number')
        return None, None

    def _metadata(self, release, query_title, query_artist, title=None, artist=None):
        label, catalog = self._label(release)
        artist = artist or release.get('artist-credit-phrase', '')
        title = title or release.get('title', '')
        group = release.get('release-group', {})
        kind = (group.get('primary-type') or group.get('type') or '').lower()
        return TrackMetadata(
            release_type=kind if kind in ('single', 'ep', 'album') else '',
            title=title, artist=artist, album=release.get('title', ''),
            label=label, catalog_number=catalog, source=self.name,
            url=f"https://musicbrainz.org/release/{release['id']}" if release.get('id') else '',
            confidence=confidence(query_title, query_artist, title, artist))

    def search(self, query: AlbumQuery):
        artist = primary_artist(query.artist)
        # 1. Une seule requête : la recherche de release contient déjà le label
        found = self._patient(self.client.search_releases, 
            artist=artist, release=search_title(query.album), strict=True, limit=10)
        best = pick_best([self._metadata(r, query.album, query.artist)
                          for r in found.get('release-list', [])],
                         query.album, query.label, query.kind)
        if best and best.confidence >= THRESHOLD and self._fits(best, query):
            return best

        # 2. Repli par morceau (tag d'album différent de la base)
        found = self._patient(self.client.search_recordings, 
            artist=artist, recording=search_title(query.title), strict=True, limit=5)
        for recording in found.get('recording-list', []):
            title = recording.get('title', '')
            credit = recording.get('artist-credit-phrase', '')
            if confidence(query.title, query.artist, title, credit) < THRESHOLD:
                continue
            # la sortie qui correspond au fichier, sinon la première (pour le label)
            releases = sorted(recording.get('release-list', []), key=lambda r: not self._fits(
                self._metadata(r, query.album, query.artist), query))
            for release in releases[:1]:
                result = self._release_by_id(release['id'], query, title, credit)
                if result and (self._fits(result, query) or not best
                               or best.confidence < THRESHOLD):
                    return result
            break
        return best if best and best.confidence >= THRESHOLD else None

    @staticmethod
    def _fits(found, query) -> bool:
        return same_release(found.album, found.release_type, query.album, query.kind)

    def search_batch(self, queries):
        """Plusieurs sorties en une seule requête. Retourne un résultat (ou None) par demande."""
        def quoted(text):
            return text.replace('\\', '\\\\').replace('"', '\\"')
        lucene = ' OR '.join(
            f'(release:"{quoted(search_title(q.album))}" AND artist:"{quoted(primary_artist(q.artist))}")'
            for q in queries)
        releases = self._patient(self.client.search_releases, query=lucene, limit=100).get('release-list', [])
        results = []
        for query in queries:
            best = pick_best([self._metadata(r, query.album, query.artist) for r in releases],
                             query.album, query.label, query.kind)
            sure = best and best.confidence >= CONFIDENT and self._fits(best, query)
            results.append(best if sure else None)
        return results

    def _release_by_id(self, release_id, query, title, artist):
        release = self._patient(self.client.get_release_by_id, release_id, includes=['labels', 'release-groups'])['release']
        metadata = self._metadata(release, query.title, query.artist, title=title, artist=artist)
        return metadata if metadata.label else None

    def by_isrc(self, isrc: str, query: AlbumQuery):
        try:
            found = self._patient(self.client.get_recordings_by_isrc, isrc, includes=['releases'])
        except musicbrainzngs.ResponseError as error:
            if getattr(error.cause, 'code', None) == 404:
                return None
            raise
        for recording in found.get('isrc', {}).get('recording-list', [])[:1]:
            releases = recording.get('release-list', [])
            wanted = [r for r in releases
                      if confidence(query.album, query.artist, r.get('title', ''), query.artist) >= THRESHOLD]
            for release in (wanted or releases)[:2]:
                result = self._release_by_id(release['id'], query, query.title, query.artist)
                if result:
                    result.confidence = 100.0
                    return result
        return None
