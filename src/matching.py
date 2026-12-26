"""Comparaison de titres et d'artistes."""
import re

THRESHOLD = 60.0       # en dessous, le résultat est rejeté
CONFIDENT = 85.0       # au-dessus, inutile d'interroger un autre service

_SUFFIX = re.compile(r'\s*(?:-\s*(?:single|ep)|\((?:single|ep)\))\s*$', re.IGNORECASE)
_SINGLE = re.compile(r'\s*(?:-\s*single|\(single\))\s*$', re.IGNORECASE)
_BRACKETS = re.compile(r'\([^()]*\)|\[[^\[\]]*\]')
_ARTIST_SEP = re.compile(r'\s*(?:,|&|\s(?:feat\.?|ft\.?|vs\.?|x)\s)\s*', re.IGNORECASE)


def strip_release_suffix(text: str) -> str:
    """Retire « - Single », « - EP », « (Single) »."""
    return _SUFFIX.sub('', text or '').strip()


def strip_single(text: str) -> str:
    """Retire seulement « - Single » ou « (Single) »."""
    return _SINGLE.sub('', text or '').strip() or text


def search_title(text: str) -> str:
    """Titre sans suffixe ni parenthèses, pour les requêtes."""
    text = strip_release_suffix(text)
    return ' '.join(_BRACKETS.sub(' ', text).split()) or text


def primary_artist(artist: str) -> str:
    return _ARTIST_SEP.split(artist or '')[0].strip() or (artist or '').strip()


def normalize(text: str) -> str:
    text = ''.join(c for c in (text or '').lower() if c.isalnum() or c.isspace())
    return ' '.join(text.split())


def ratio(a: str, b: str) -> float:
    """Similarité de Levenshtein entre 0 et 1."""
    if not a or not b:
        return 0.0
    previous = list(range(len(b) + 1))
    for i, ca in enumerate(a, 1):
        current = [i]
        for j, cb in enumerate(b, 1):
            current.append(min(previous[j] + 1, current[j - 1] + 1, previous[j - 1] + (ca != cb)))
        previous = current
    return 1 - previous[-1] / max(len(a), len(b))


def confidence(title: str, artist: str, result_title: str, result_artist: str) -> float:
    """Score 0-100 : titre 60 %, artiste 40 %. Titre ou artiste trop différent = rejet."""
    q_title, r_title = normalize(search_title(title)), normalize(search_title(result_title))
    title_ratio = ratio(q_title, r_title)
    artist_ratio = max(
        ratio(normalize(artist), normalize(result_artist)),
        ratio(normalize(primary_artist(artist)), normalize(primary_artist(result_artist))),
    )
    if not title_ratio or not artist_ratio:
        return 0.0
    score = (title_ratio * 0.6 + artist_ratio * 0.4) * 100
    contained = f' {q_title} ' in f' {r_title} ' or f' {r_title} ' in f' {q_title} '
    if contained:
        score = min(100.0, score + 20)
    if artist_ratio < 0.5 or (title_ratio < 0.6 and not contained):
        score = min(score, THRESHOLD - 1)
    return score
