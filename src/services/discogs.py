"""Discogs : première page de résultats uniquement."""
import discogs_client
from discogs_client.exceptions import HTTPError

from cache import RateLimiter
from matching import confidence, primary_artist, search_title
from models import TrackMetadata
from services.base import AlbumQuery, ServiceUnavailable, pick_best


class DiscogsService:
    key, name = 'discogs', 'Discogs'

    def __init__(self, token='', consumer_key='', consumer_secret='', client=None):
        if client is None:
            if token:
                client = discogs_client.Client('AMTU/1.1', user_token=token)
            elif consumer_key and consumer_secret:
                client = discogs_client.Client(
                    'AMTU/1.1', consumer_key=consumer_key, consumer_secret=consumer_secret)
            else:
                raise ValueError("token Discogs manquant")
        self.client = client
        self.limiter = RateLimiter(1.1)     # 60 requêtes/minute

    def _page(self, **fields):
        self.limiter.wait()
        try:
            results = self.client.search(type='release', **fields)
            results.per_page = 10
            return [item.data for item in results.page(1)]
        except HTTPError as error:
            if error.status_code in (401, 403, 429):
                raise ServiceUnavailable(f"HTTP {error.status_code}") from error
            raise

    def test(self) -> None:
        self._page(artist="Noisia")

    def _metadata(self, data: dict, query: AlbumQuery) -> TrackMetadata:
        # Les résultats de recherche ont un titre « Artiste - Titre »
        artist, separator, title = data.get('title', '').partition(' - ')
        if not separator:
            artist, title = '', artist
        artist = artist.rstrip('*')
        labels = data.get('label') or [None]
        catalog = data.get('catno')
        return TrackMetadata(
            title=title, artist=artist, album=title, label=labels[0],
            catalog_number=None if (catalog or '').lower() == 'none' else catalog,
            source=self.name, confidence=confidence(query.album, query.artist, title, artist))

    def search(self, query: AlbumQuery):
        rows = self._page(artist=primary_artist(query.artist),
                          release_title=search_title(query.album))
        return pick_best([self._metadata(row, query) for row in rows], query.album)
