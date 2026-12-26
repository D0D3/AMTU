"""MusicBrainz (limite de 1 requête/seconde gérée par musicbrainzngs)."""
import logging

import musicbrainzngs

from matching import THRESHOLD, confidence, primary_artist, search_title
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

    def __init__(self, client=musicbrainzngs):
        self.client = client
        client.set_useragent("AMTU", "1.1")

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
        return TrackMetadata(
            title=title, artist=artist, album=release.get('title', ''),
            label=label, catalog_number=catalog, source=self.name,
            confidence=confidence(query_title, query_artist, title, artist))

    def search(self, query: AlbumQuery):
        artist = primary_artist(query.artist)
        # 1. Une seule requête : la recherche de release contient déjà le label
        found = self.client.search_releases(
            artist=artist, release=search_title(query.album), strict=True, limit=10)
        best = pick_best([self._metadata(r, query.album, query.artist)
                          for r in found.get('release-list', [])], query.album)
        if best and best.confidence >= THRESHOLD:
            return best

        # 2. Repli par morceau (tag d'album différent de la base)
        found = self.client.search_recordings(
            artist=artist, recording=search_title(query.title), strict=True, limit=5)
        for recording in found.get('recording-list', []):
            title = recording.get('title', '')
            credit = recording.get('artist-credit-phrase', '')
            if confidence(query.title, query.artist, title, credit) < THRESHOLD:
                continue
            for release in recording.get('release-list', [])[:1]:
                result = self._release_by_id(release['id'], query, title, credit)
                if result:
                    return result
            break
        return None

    def _release_by_id(self, release_id, query, title, artist):
        release = self.client.get_release_by_id(release_id, includes=['labels'])['release']
        metadata = self._metadata(release, query.title, query.artist, title=title, artist=artist)
        return metadata if metadata.label else None

    def by_isrc(self, isrc: str, query: AlbumQuery):
        try:
            found = self.client.get_recordings_by_isrc(isrc, includes=['releases'])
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
