"""Éléments communs aux services."""
from dataclasses import dataclass
from typing import List, Optional

from matching import THRESHOLD, normalize, ratio, same_label, same_release
from models import TrackMetadata


@dataclass(frozen=True)
class AlbumQuery:
    artist: str
    album: str       # sans suffixe « - Single »
    title: str
    isrc: str = ""
    label: str = ""   # label déjà présent dans le fichier
    kind: str = ""    # « single », « ep » ou « » (album)


class ServiceUnavailable(Exception):
    """Le service ne doit plus être appelé pendant ce traitement (quota, clés)."""


def pick_best(candidates: List[TrackMetadata], wanted_title: str,
              wanted_label: str = '', wanted_kind: str = '') -> Optional[TrackMetadata]:
    """Meilleur candidat ayant un label : d'abord la bonne sortie, puis le plus fort pourcentage."""
    with_label = [c for c in candidates if c.label and c.label.lower() != '[no label]']
    if not with_label:
        return None
    wanted = normalize(wanted_title)
    return max(with_label, key=lambda c: (
        c.confidence >= THRESHOLD
        and same_release(c.album, c.release_type, wanted_title, wanted_kind),
        c.confidence, ratio(wanted, normalize(c.album)),
        same_label(c.label, wanted_label), bool(c.catalog_number)))
