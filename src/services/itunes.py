"""iTunes Search (gratuit, sans clé) : le label vient de la mention ℗ de l'album.

Le genre d'iTunes n'est volontairement jamais repris.
"""
import re

import requests

from cache import RateLimiter
from matching import confidence, primary_artist, search_title
from models import TrackMetadata
from services.base import AlbumQuery, ServiceUnavailable, pick_best

URL = 'https://itunes.apple.com/search'
_PREFIX = re.compile(r'^\s*(?:(?:℗|©|\(p\)|\(c\))\s*)*(?:\d{4}\s+)?', re.IGNORECASE)
_LICENSE = re.compile(r'under\s+(?:an?\s+)?(?:exclusive\s+)?licen[cs]e\s+to\s+(.+)$', re.IGNORECASE)

_COMPANY = re.compile(r'[\s,]+(?:limited|ltd)\.?$', re.IGNORECASE)


def label_from_copyright(text: str):
    """« ℗ 2012 Vision Recordings » -> « Vision Recordings »."""
    label = _PREFIX.sub('', text or '')
    licensed = _LICENSE.search(label)
    if licensed:
        label = licensed.group(1)
    label = _COMPANY.sub('', label.strip()).rstrip('.').strip()
    return label or None


class ITunesService:
    key, name = 'itunes', 'iTunes'

    def __init__(self, session=None):
        self.session = session or requests.Session()
        self.limiter = RateLimiter(3.1)     # environ 20 requêtes/minute

    def _albums(self, term: str, limit: int = 10):
        self.limiter.wait()
        response = self.session.get(
            URL, params={'term': term, 'entity': 'album', 'limit': limit}, timeout=10)
        if response.status_code in (403, 429):
            raise ServiceUnavailable(f"HTTP {response.status_code}")
        response.raise_for_status()
        return response.json().get('results', [])

    def test(self) -> None:
        self._albums('Noisia', limit=1)

    def search(self, query: AlbumQuery):
        rows = self._albums(f"{primary_artist(query.artist)} {search_title(query.album)}")
        results = []
        for row in rows:
            title, artist = row.get('collectionName', ''), row.get('artistName', '')
            results.append(TrackMetadata(
                title=title, artist=artist, album=title, source=self.name,
                url=row.get('collectionViewUrl', ''),
                label=label_from_copyright(row.get('copyright', '')),
                confidence=confidence(query.album, query.artist, title, artist)))
        return pick_best(results, query.album)
