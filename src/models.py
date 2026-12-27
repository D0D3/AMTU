# models.py
from dataclasses import dataclass, field
from typing import Optional

@dataclass
class TrackMetadata:
    """Structure pour stocker les métadonnées d'une piste."""
    title: str
    artist: str
    album: str
    label: Optional[str] = None
    catalog_number: Optional[str] = None
    artist_sort: Optional[str] = None
    is_single: bool = False
    release_type: str = ""      # « single », « ep », « album » ou inconnu
    confidence: float = 0.0
    source: str = ""
    year: Optional[int] = None
    genre: Optional[str] = None
    url: str = ""               # fiche de la sortie chez le service
    origins: dict = field(default_factory=dict)     # champ repris d'un autre service -> [nom, lien]
