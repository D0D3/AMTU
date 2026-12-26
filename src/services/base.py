"""Éléments communs aux services."""
from dataclasses import dataclass
from typing import List, Optional

from matching import normalize, ratio
from models import TrackMetadata


@dataclass(frozen=True)
class AlbumQuery:
    artist: str
    album: str       # sans suffixe « - Single »
    title: str
    isrc: str = ""


class ServiceUnavailable(Exception):
    """Le service ne doit plus être appelé pendant ce traitement (quota, clés)."""


def pick_best(candidates: List[TrackMetadata], wanted_title: str) -> Optional[TrackMetadata]:
    """Meilleur candidat ayant un label ; à égalité, titre exact puis numéro de catalogue."""
    with_label = [c for c in candidates if c.label and c.label.lower() != '[no label]']
    if not with_label:
        return None
    wanted = normalize(wanted_title)
    return max(with_label, key=lambda c: (
        c.confidence, ratio(wanted, normalize(c.album)), bool(c.catalog_number)))
