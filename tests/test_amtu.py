import json
import re
import stat
import threading
from pathlib import Path

import pytest
from mutagen.id3 import ID3, TALB, TCOM, TCON, TIT2, TPE1, TPE2

import matching
from cache import MISS, Cache
from genre_manager import GenreManager
from locale_manager import LocaleManager
from models import TrackMetadata
from processor import Lookup, Processor, group_by_album
from services.base import AlbumQuery, ServiceUnavailable
from services.discogs import DiscogsService
from services.itunes import ITunesService, label_from_copyright
from services.musicbrainz import MusicBrainzService
from settings import Settings
from tagging import read_tags, update_tags

ROOT = Path(__file__).parent.parent
QUERY = AlbumQuery("Noisia", "Split the Atom", "Machine Gun")


def mp3(path, title="Song", artist="Artist", album="Album", album_artist=None):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(b"")
    tags = ID3()
    tags.add(TIT2(encoding=3, text=[title]))
    tags.add(TPE1(encoding=3, text=[artist]))
    tags.add(TALB(encoding=3, text=[album]))
    if album_artist:
        tags.add(TPE2(encoding=3, text=[album_artist]))
    tags.save(path)
    return path


def result(label="Vision", confidence=100.0, source="X"):
    return TrackMetadata(title="t", artist="Noisia", album="Split the Atom",
                         label=label, confidence=confidence, source=source)


def test_confidence():
    assert matching.confidence("Sour (feat. Jaynee) - Single", "Royalston", "Sour", "Royalston") == 100
    assert matching.confidence("Sour", "Royalston", "Cerulean Blue", "Royalston") < 60
    assert matching.confidence("Sour", "Royalston", "Sour", "Metallica") < 60
    assert matching.primary_artist("FooR, hiRobbie & DJ Seduction") == "FooR"


def test_grouping_keeps_homonym_albums_apart(tmp_path):
    files = [mp3(tmp_path / "a" / "1.mp3", album="Greatest Hits", artist="A"),
             mp3(tmp_path / "b" / "1.mp3", album="Greatest Hits", artist="B")]
    assert len(group_by_album([read_tags(f) for f in files])) == 2


def test_custom_genres_are_loaded(tmp_path):
    path = tmp_path / "genres.json"
    path.write_text(json.dumps({"labels": {"Critical Music": "Drum & Bass"}}))
    manager = GenreManager()
    assert manager.load_custom_mappings(path)
    assert manager.label_genre_rules["critical music"] == "Drum & Bass"
    assert GenreManager().load_custom_mappings()   # fichier réel du projet


def test_update_tags_keeps_album_artist_and_mtime(tmp_path):
    path = mp3(tmp_path / "1.mp3", album="Song - Single", album_artist="Various Artists")
    before = path.stat().st_mtime
    data = result()
    data.catalog_number = "VSN001"
    changes = update_tags(path, data, GenreManager())
    tags = ID3(path)
    assert str(tags["TCOM"]) == "Vision" and str(tags["GRP1"]) == "VSN001"
    assert str(tags["TPE2"]) == "Various Artists"
    assert "album_artist" not in changes and path.stat().st_mtime == before
    assert update_tags(path, data, GenreManager()) == {}


def test_settings_migration(tmp_path):
    keys, config, target = tmp_path / "keys.json", tmp_path / "config.json", tmp_path / "settings.json"
    keys.write_text(json.dumps({"discogs": {"token": "old", "consumer_key": "ck"},
                                "spotify": {"client_id": "id"}}))   # ignoré
    config.write_text(json.dumps({"discogs_token": "new", "spotify_client_id": "",
                                  "services": {"discogs": True}}))
    data = Settings(target, config, keys).data
    assert data["discogs"] == {"token": "new", "consumer_key": "ck", "consumer_secret": ""}
    assert "spotify" not in data and data["services"]["discogs"]
    assert stat.S_IMODE(target.stat().st_mode) == 0o600
    assert keys.exists() and config.exists()


def test_cache_expires_not_found_first(tmp_path, monkeypatch):
    cache = Cache(tmp_path / "c.json")
    cache.set("found", {"a": 1})
    cache.set("none", None)
    cache.save()
    cache = Cache(tmp_path / "c.json")
    assert cache.get("none") is None and cache.get("absent") is MISS
    import cache as module
    now = module.time.time()
    monkeypatch.setattr(module.time, "time", lambda: now + 4 * 86400)
    assert cache.get("none") is MISS and cache.get("found") == {"a": 1}


def test_musicbrainz_uses_one_strict_request():
    calls = []

    class Client:
        def set_useragent(self, *args): pass

        def search_releases(self, **kwargs):
            calls.append(kwargs)
            return {"release-list": [{"title": "Split the Atom", "artist-credit-phrase": "Noisia",
                                      "label-info-list": [{"label": {"name": "Vision"},
                                                           "catalog-number": "V1"}]}]}

    found = MusicBrainzService(Client()).search(QUERY)
    assert (found.label, found.catalog_number) == ("Vision", "V1")
    assert len(calls) == 1 and calls[0]["strict"]


def test_discogs_reads_first_page_only():
    class Item:
        data = {"title": "Noisia - Split The Atom", "label": ["Vision"], "catno": "V1"}

    class Results:
        def page(self, number):
            assert number == 1
            return [Item()]

        def __iter__(self):
            raise AssertionError("toutes les pages seraient téléchargées")

    class Client:
        def search(self, **kwargs):
            assert "format" not in kwargs
            return Results()

    found = DiscogsService(client=Client()).search(QUERY)
    assert (found.label, found.confidence) == ("Vision", 100)


def test_discogs_token_is_sent_as_user_token():
    assert type(DiscogsService(token="abc").client._fetcher).__name__ == "UserTokenRequestsFetcher"


def test_quota_stops_service_for_the_run(tmp_path):
    broken = Fake("discogs", error=ServiceUnavailable("HTTP 429"))
    finder = lookup(tmp_path, broken)
    for n in range(3):
        finder.find(AlbumQuery("Noisia", f"Album {n}", "t"), threading.Event())
    assert broken.calls == 1


class Fake:
    def __init__(self, key, value=None, error=None):
        self.key = self.name = key
        self.value, self.error, self.calls = value, error, 0

    def search(self, query):
        self.calls += 1
        if self.error:
            raise self.error
        return self.value


def lookup(tmp_path, *services):
    return Lookup(services, Cache(tmp_path / "c.json"), lambda *a: None, lambda *a: "")


def test_lookup_stops_early_and_caches(tmp_path):
    first, second = Fake("musicbrainz", result()), Fake("discogs", result())
    finder = lookup(tmp_path, first, second)
    for _ in range(2):
        assert finder.find(QUERY, threading.Event()).label == "Vision"
    assert (first.calls, second.calls) == (1, 0)


def test_errors_are_not_cached(tmp_path):
    broken = Fake("musicbrainz", error=OSError("réseau"))
    finder = lookup(tmp_path, broken)
    finder.find(QUERY, threading.Event())
    finder.find(QUERY, threading.Event())
    assert broken.calls == 2


def test_processor_end_to_end(tmp_path):
    mp3(tmp_path / "music" / "1.mp3", artist="Noisia", album="Split the Atom")
    mp3(tmp_path / "music" / "._hidden.mp3")
    (tmp_path / "music" / "bad.mp3").write_bytes(b"not audio")
    messages = []
    processor = Processor([Fake("musicbrainz", result())], Cache(tmp_path / "c.json"), GenreManager(),
                          lambda key, *a: key, lambda *a: messages.append(a), tmp_path / "logs")
    processor.run(tmp_path / "music")
    assert (processor.total, processor.updated, len(processor.error_records)) == (1, 1, 1)
    assert messages[-1][0] == 100 and (tmp_path / "logs" / "error_log.csv").exists()


def test_every_translation_key_exists():
    source = "\n".join(p.read_text(encoding="utf-8") for p in (ROOT / "src").rglob("*.py"))
    keys = set(re.findall(r"""\bt\(\s*['"]([a-z0-9_.]+)['"]""", source))
    keys |= set(re.findall(r"""get_text\(\s*['"]([a-z0-9_.]+)['"]""", source))
    keys |= set(re.findall(r"""['"](gui\.[a-z0-9_.]+)['"]""", source))
    keys |= {f"summary.{f}" for f in ("label", "catalog", "genre")}
    for name in ("musicbrainz", "discogs", "itunes"):
        keys |= {f"api.initialization.connection.{name}", f"api.initialization.error.{name}"}
    manager = LocaleManager(str(ROOT / "i18n"))
    for locale in manager.available_locales:
        manager.set_locale(locale)
        assert [k for k in sorted(keys) if manager.get_text(k) == k] == [], locale


def test_unstable_service_goes_last(tmp_path):
    broken, discogs = Fake("musicbrainz", error=OSError("503")), Fake("discogs", result())
    finder = lookup(tmp_path, broken, discogs)
    for n in range(6):
        finder.find(AlbumQuery("Noisia", f"Album {n}", "t"), threading.Event())
    assert broken.calls == 3 and discogs.calls == 6


def test_filled_fields_are_kept(tmp_path):
    path = mp3(tmp_path / "1.mp3")
    tags = ID3(path)
    tags.add(TCOM(encoding=3, text=["Monstercat"]))
    tags.add(TCON(encoding=3, text=["dance"]))
    tags.save()
    data = result(label="Arkade")
    data.catalog_number = "ARK1"
    changes = update_tags(path, data, GenreManager())
    assert set(changes) == {"album_artist"}   # ni label, ni genre, ni catalogue d'un autre label
    assert update_tags(path, data, GenreManager(), keep_existing=False)["label"] == "Arkade"


def test_single_is_removed_even_without_result(tmp_path):
    path = mp3(tmp_path / "music" / "1.mp3", album="Sour - Single")
    ep = mp3(tmp_path / "music" / "2.mp3", album="Down I Go - EP")
    processor = Processor([Fake("musicbrainz")], Cache(tmp_path / "c.json"), GenreManager(),
                          lambda key, *a: key, lambda *a: None, tmp_path / "logs")
    processor.run(tmp_path / "music")
    assert str(ID3(path)["TALB"]) == "Sour" and str(ID3(ep)["TALB"]) == "Down I Go - EP"
    assert (processor.cleaned, processor.updated) == (1, 1)


def test_user_mapping_beats_filled_genre(tmp_path):
    rules = tmp_path / "g.json"
    rules.write_text(json.dumps({"genres": {"dance": "Drum & Bass"}}))
    genres = GenreManager()
    genres.load_custom_mappings(rules)
    path = mp3(tmp_path / "music" / "1.mp3")
    tags = ID3(path)
    tags.add(TCON(encoding=3, text=["Dance"]))
    tags.save()
    processor = Processor([Fake("musicbrainz")], Cache(tmp_path / "c.json"), genres,
                          lambda key, *a: key, lambda *a: None, tmp_path / "logs")
    processor.run(tmp_path / "music")            # même sans résultat
    assert str(ID3(path)["TCON"]) == "Drum & Bass"
    assert processor.not_found_records[0]["beatport"] == "https://www.beatport.com/search?q=Artist+Album"
    assert processor.not_found_records[0]["spotify"] == "https://open.spotify.com/search/Artist%20Song"


def test_itunes_label_without_genre():
    assert label_from_copyright("℗ 2012 Vision Recordings") == "Vision Recordings"
    assert label_from_copyright("℗ 2020 X under exclusive license to Ram Records.") == "Ram Records"

    assert label_from_copyright("℗ 2024 Hospital Records Limited") == "Hospital Records"

    class Response:
        status_code = 200

        def raise_for_status(self): pass

        def json(self):
            return {"results": [{"collectionName": "Split the Atom", "artistName": "Noisia",
                                 "copyright": "℗ 2012 Vision", "primaryGenreName": "Dance"}]}

    class Session:
        def get(self, *args, **kwargs):
            return Response()

    found = ITunesService(Session()).search(QUERY)
    assert (found.label, found.genre) == ("Vision", None)


def test_album_is_retried_after_an_outage(tmp_path):
    class Flaky(Fake):
        def search(self, query):
            self.calls += 1
            if self.calls == 1:
                raise OSError("HTTP Error 503")
            return result()

    mp3(tmp_path / "music" / "1.mp3", artist="Noisia", album="Split the Atom")
    flaky = Flaky("musicbrainz")
    processor = Processor([flaky], Cache(tmp_path / "c.json"), GenreManager(),
                          lambda key, *a: key, lambda *a: None, tmp_path / "logs")
    processor.run(tmp_path / "music")
    assert flaky.calls == 2 and processor.updated == 1 and not processor.not_found_records


def test_one_result_row_per_album(tmp_path):
    mp3(tmp_path / "music" / "a" / "1.mp3", artist="Noisia", album="Split the Atom")
    mp3(tmp_path / "music" / "a" / "2.mp3", artist="Noisia", album="Split the Atom")
    rows = []
    processor = Processor([Fake("musicbrainz", result())], Cache(tmp_path / "c.json"), GenreManager(),
                          lambda key, *a: key, lambda *a: None, tmp_path / "logs", on_result=rows.append)
    processor.run(tmp_path / "music")
    assert [(r["label"], r["status"], r["source"]) for r in rows] == [("Vision", "found", "X")]
    assert rows[0]["beatport"].startswith("https://www.beatport.com/search?q=Noisia")
