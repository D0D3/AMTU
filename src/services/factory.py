"""Création d'un service à partir de son nom et de ses clés (commun aux deux interfaces)."""
from services.discogs import DiscogsService
from services.itunes import ITunesService
from services.musicbrainz import MusicBrainzService


def build_service(name: str, keys: dict):
    if name == 'discogs':
        return DiscogsService(keys.get('token', ''), keys.get('consumer_key', ''),
                              keys.get('consumer_secret', ''))
    if name == 'itunes':
        return ITunesService()
    return MusicBrainzService(contact=keys.get('contact', ''))
