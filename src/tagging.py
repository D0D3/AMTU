"""Lecture et écriture des tags ID3."""
import logging
import os
from dataclasses import dataclass, replace
from pathlib import Path

from mutagen.id3 import GRP1, ID3, TALB, TCOM, TCON, TIT2, TPE1, TPE2

from matching import same_label, strip_single
from models import TrackMetadata

logger = logging.getLogger(__name__)


@dataclass
class FileTags:
    path: Path
    title: str = ''
    artist: str = ''
    album: str = ''
    album_artist: str = ''
    isrc: str = ''
    label: str = ''
    catalog: str = ''
    genre: str = ''
    track: str = ''     # « 3 » ou « 3/12 »
    disc: str = ''

    @property
    def complete(self) -> bool:
        return all((self.label, self.catalog, self.genre, self.album_artist))


def _text(audio, frame: str) -> str:
    value = audio.get(frame)
    return str(value.text[0]) if value and value.text else ''


def read_tags(path: Path) -> FileTags:
    """Une seule lecture par fichier. Lève une exception sans en-tête ID3 valide."""
    audio = ID3(str(path))
    return FileTags(
        path=path, title=_text(audio, 'TIT2'), artist=_text(audio, 'TPE1'),
        album=_text(audio, 'TALB'), album_artist=_text(audio, 'TPE2'), isrc=_text(audio, 'TSRC'),
        label=_text(audio, 'TCOM'), catalog=_text(audio, 'GRP1'), genre=_text(audio, 'TCON'),
        track=_text(audio, 'TRCK'), disc=_text(audio, 'TPOS'))


def _save(audio, path: Path, changes: dict) -> None:
    """Enregistre en conservant la date de modification."""
    times = os.stat(path)
    audio.save(v2_version=4)
    os.utime(path, (times.st_atime, times.st_mtime))
    logger.info("%s : %s", path.name, changes)


def _set_genre(audio, genre: str) -> None:
    audio.delall('TCON')
    audio['TCON'] = TCON(encoding=3, text=[genre])


def _drop_single(audio, changes: dict) -> None:
    """« - Single » reste tant qu'il n'y a pas de numéro de catalogue : c'est le repère
    des morceaux à compléter à la main."""
    album = _text(audio, 'TALB')
    cleaned = strip_single(album)
    if cleaned != album and _text(audio, 'GRP1'):
        audio['TALB'] = TALB(encoding=3, text=[cleaned])
        changes['album'] = cleaned


def clean_file(path: Path, genres, protected=()) -> dict:
    """Sans recherche : « - Single » si le catalogue est connu, et les règles de genre."""
    audio = ID3(str(path))
    changes = {}
    if 'album' not in protected:
        _drop_single(audio, changes)
    current = _text(audio, 'TCON')
    genre = genres.user_genre(_text(audio, 'TCOM'), [_text(audio, 'TPE1')], current)
    if genre and genre != current and 'genre' not in protected:
        _set_genre(audio, genre)
        changes['genre'] = genre
    if changes:
        _save(audio, path, changes)
    return changes


def _new_genre(metadata: TrackMetadata, current: str, genres) -> str:
    label = (metadata.label or '').lower()
    artist = (metadata.artist or '').lower()
    if label in genres.label_genre_rules:
        return genres.label_genre_rules[label]
    if artist in genres.artist_genre_rules:
        return genres.artist_genre_rules[artist]
    if current:
        return genres.genre_mapping.get(current.lower(), current)
    return genres.detect_genre(metadata)


def update_tags(path: Path, metadata: TrackMetadata, genres, fill_album_artist: bool = True,
                keep_existing: bool = True, protected=()) -> dict:
    """Écrit label (compositeur), catalogue et genre. Retourne les champs modifiés.

    Avec keep_existing, un champ déjà rempli n'est jamais remplacé. Les champs
    « protected » (saisis à la main) ne sont jamais touchés, même vides.
    """
    audio = ID3(str(path))
    changes = {}
    label = _text(audio, 'TCOM')
    catalog = _text(audio, 'GRP1')
    genre = _text(audio, 'TCON')
    # Un label différent déjà présent : le catalogue trouvé ne lui correspond pas
    other_label = False
    if (keep_existing and label) or 'label' in protected:
        other_label = not same_label(metadata.label, label)
        metadata = replace(metadata, label=label)

    if 'label' not in protected and metadata.label and (not label or (not keep_existing and label.lower() != metadata.label.lower())):
        audio['TCOM'] = TCOM(encoding=3, text=[metadata.label])
        changes['label'] = metadata.label

    new_catalog = metadata.catalog_number
    if (new_catalog and 'catalog' not in protected and not other_label and new_catalog.lower() != catalog.lower()
            and not (keep_existing and catalog)):
        audio['GRP1'] = GRP1(encoding=3, text=[new_catalog])
        changes['catalog'] = new_catalog

    # Les règles de l'utilisateur priment, même sur un genre déjà rempli
    new_genre = genres.user_genre(metadata.label, [_text(audio, 'TPE1'), metadata.artist], genre)
    if not new_genre and not (keep_existing and genre):
        new_genre = _new_genre(metadata, genre, genres)
        new_genre = genres.custom['genres'].get(new_genre.lower(), new_genre)
    if new_genre and new_genre != genre and 'genre' not in protected:
        _set_genre(audio, new_genre)
        changes['genre'] = new_genre

    # L'artiste de l'album n'est jamais écrasé
    if fill_album_artist and 'artist' not in protected and metadata.artist and not _text(audio, 'TPE2'):
        audio['TPE2'] = TPE2(encoding=3, text=[metadata.artist])
        changes['album_artist'] = metadata.artist

    if 'album' not in protected:
        _drop_single(audio, changes)
    if changes:
        _save(audio, path, changes)
    return changes


EDITABLE = {'title': TIT2, 'album': TALB, 'label': TCOM, 'catalog': GRP1, 'genre': TCON}


def edit_tags(path: Path, changes: dict, previous_artist: str = '') -> dict:
    """Écrit les valeurs saisies à la main. Une valeur vide efface le champ.

    « artist » remplace l'artiste du morceau ; l'artiste de l'album n'est changé
    que s'il était identique à l'ancien (compilations préservées).
    """
    audio = ID3(str(path))
    written = {}

    def put(frame, value):
        name = frame.__name__
        if _text(audio, name) == value:
            return False
        audio.delall(name)
        if value:
            audio.add(frame(encoding=3, text=[value]))
        return True

    for field, frame in EDITABLE.items():
        if field in changes and put(frame, changes[field]):
            written[field] = changes[field]
    if 'artist' in changes:
        renamed = previous_artist and _text(audio, 'TPE2') == previous_artist
        album = put(TPE2, changes['artist']) if renamed else False
        if put(TPE1, changes['artist']) or album:
            written['artist'] = changes['artist']
    if written.get('catalog') and 'album' not in changes:
        _drop_single(audio, written)
    if written:
        _save(audio, path, written)
    return written
