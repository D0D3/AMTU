import json
import re
import stat
import threading
from pathlib import Path

import musicbrainzngs
import pytest
from mutagen.id3 import ID3, TALB, TCOM, TCON, TIT2, TPE1, TPE2

import matching
from cache import MISS, Cache
from genre_manager import GenreManager
from locale_manager import LocaleManager
from models import TrackMetadata
from processor import Lookup, Processor, group_by_album
from services.base import AlbumQuery, ServiceUnavailable, pick_best
from tagging import clean_file, edit_tags, update_tags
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
    complete = result()
    complete.catalog_number = "VSN1"
    first, second = Fake("musicbrainz", complete), Fake("discogs", result())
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


def test_musicbrainz_stays_first_when_unstable(tmp_path):
    broken, discogs = Fake("musicbrainz", error=OSError("503")), Fake("discogs", result())
    finder = lookup(tmp_path, broken, discogs)
    for n in range(6):
        finder.find(AlbumQuery("Noisia", f"Album {n}", "t"), threading.Event())
    assert broken.calls == 6 and discogs.calls == 6     # MusicBrainz reste toujours interrogé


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


def test_single_is_kept_without_catalog(tmp_path):
    path = mp3(tmp_path / "music" / "1.mp3", album="Sour - Single")
    ep = mp3(tmp_path / "music" / "2.mp3", album="Down I Go - EP")
    processor = Processor([Fake("musicbrainz")], Cache(tmp_path / "c.json"), GenreManager(),
                          lambda key, *a: key, lambda *a: None, tmp_path / "logs")
    processor.run(tmp_path / "music")
    assert str(ID3(path)["TALB"]) == "Sour - Single" and str(ID3(ep)["TALB"]) == "Down I Go - EP"
    assert (processor.cleaned, processor.updated) == (0, 0)     # aucun catalogue : rien ne change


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


def test_one_update_per_track(tmp_path):
    mp3(tmp_path / "music" / "a" / "1.mp3", artist="Noisia", album="Split the Atom")
    mp3(tmp_path / "music" / "a" / "2.mp3", artist="Noisia", album="Split the Atom")
    updates = []
    Processor([Fake("musicbrainz", result())], Cache(tmp_path / "c.json"), GenreManager(),
              lambda key, *a: key, lambda *a: None, tmp_path / "logs",
              on_track=lambda path, fields: updates.append((path, fields))).run(tmp_path / "music")
    assert sorted(Path(path).name for path, _ in updates) == ["1.mp3", "2.mp3"]
    assert all(f["status"] == "nocatalog" and f["label"] == "Vision" for _, f in updates)


def test_catalog_is_completed_by_the_next_service(tmp_path):
    def fake(key, **values):
        service = type('S', (), {})()
        service.key = service.name = key
        service.search = lambda query: TrackMetadata(
            title='a', artist='Noisia', album='a', confidence=100, source=key, **values)
        return service

    def find(second, label=''):
        finder = Lookup([fake('musicbrainz', label='Vision'), second],
                        Cache(tmp_path / f'{id(second)}.json'), lambda *a: None, lambda k, *a: k)
        return finder.find(AlbumQuery('Noisia', 'a', 't', label=label), threading.Event())

    found = find(fake('discogs', label='Vision Recordings', catalog_number='VSN1', genre='Neurofunk'))
    assert (found.source, found.catalog_number, found.genre) == ('musicbrainz', 'VSN1', 'Neurofunk')
    # un autre label : son catalogue ne doit pas être repris
    assert find(fake('discogs', label='Autre', catalog_number='X1')).catalog_number is None
    # sauf si c'est le label que porte déjà le fichier
    assert find(fake('discogs', label='Autre', catalog_number='X1'), 'Autre').catalog_number == 'X1'


def test_catalog_must_come_from_the_same_release():
    kind = matching.release_kind
    assert kind('Sour - Single') == 'single' and kind('Undertow - EP') == 'ep'
    assert kind('Sour', 'Sour (feat. X)', tracks=1) == 'single' and kind('Sour', 'Sour', 9) == ''
    fits = matching.same_release
    assert fits('Sour', 'single', 'Sour', 'single') and fits('Sour', '', 'Sour', 'single')
    assert not fits('Sour', 'album', 'Sour', 'single')        # l'album homonyme
    assert not fits('Sour Summer', 'single', 'Sour', 'single')
    assert not fits('Sour (VIP Remix)', 'single', 'Sour', 'single')
    assert not fits('Sour', 'single', 'Sour', '')
    single = TrackMetadata('t', 'Noisia', 'Sour', 'Vision', 'VSN-S', confidence=90, release_type='single')
    album = TrackMetadata('t', 'Noisia', 'Sour', 'Vision', 'VSN-A', confidence=100, release_type='album')
    assert pick_best([album, single], 'Sour', '', 'single').catalog_number == 'VSN-S'
    assert pick_best([album, single], 'Sour', '', '').catalog_number == 'VSN-A'


def test_single_suffix_stays_until_a_catalog_is_known(tmp_path):
    genres = GenreManager()
    path = mp3(tmp_path / "1.mp3", album="Sour - Single")
    clean_file(path, genres)
    update_tags(path, result(), genres)
    assert str(ID3(path)['TALB']) == 'Sour - Single'
    found = result()
    found.catalog_number = 'VSN1'
    assert update_tags(path, found, genres)['album'] == 'Sour'
    other = mp3(tmp_path / "2.mp3", album="Sour - Single")
    assert edit_tags(other, {'catalog': 'ABC'})['album'] == 'Sour'


def test_grouped_request_fills_the_cache(tmp_path):
    release = {'title': 'Sour', 'artist-credit-phrase': 'Royalston',
               'release-group': {'primary-type': 'Single'},
               'label-info-list': [{'label': {'name': 'Med School'}, 'catalog-number': 'MED1'}]}
    calls = []

    class Client:
        def set_useragent(self, *a):
            pass

        def search_releases(self, **kwargs):
            calls.append(kwargs)
            return {'release-list': [release]}

    finder = Lookup([MusicBrainzService(Client())], Cache(tmp_path / 'c.json'),
                    lambda *a: None, lambda k, *a: k)
    queries = [AlbumQuery('Royalston', 'Sour', 'Sour', kind='single'),
               AlbumQuery('A "quoted" artist', 'Other', 'Other')]
    finder.prefetch(queries, threading.Event())
    assert len(calls) == 1 and ' OR ' in calls[0]['query'] and '\\"quoted' in calls[0]['query']
    assert finder.find(queries[0], threading.Event()).catalog_number == 'MED1'
    assert len(calls) == 1                  # servi par le cache, sans nouvelle requête


def test_musicbrainz_waits_when_overloaded(tmp_path):
    answers = [musicbrainzngs.NetworkError(), musicbrainzngs.NetworkError(), 'ok']

    def call():
        answer = answers.pop(0)
        if isinstance(answer, Exception):
            raise answer
        return answer

    client = type('C', (), {'set_useragent': lambda self, *a: None})()
    service, waits = MusicBrainzService(client), []
    service.pauses, service.on_wait = (0, 0, 0), waits.append
    assert service._patient(call) == 'ok' and waits == [0, 0]
    answers[:] = [musicbrainzngs.NetworkError(), 'ok']
    service.pauses = (60,)
    service.cancel.set()                        # annulation : on n'attend pas
    with pytest.raises(musicbrainzngs.NetworkError):
        service._patient(call)


def test_result_without_catalog_expires_early(tmp_path):
    cache = Cache(tmp_path / 'c.json')
    cache.set('a', {'catalog_number': None})
    cache.set('b', {'catalog_number': 'X'})
    for entry in cache._data.values():
        entry['at'] -= 10 * 86400
    assert cache.get('a') is MISS and cache.get('b') == {'catalog_number': 'X'}


def test_user_files_are_copied_once_and_never_replaced(tmp_path):
    from userdata import prepare
    old, new = tmp_path / "old", tmp_path / "profile" / "config"
    old.mkdir()
    (old / "genre_mappings.json").write_text('{"labels": {"vision": "Drum & Bass"}}')
    (old / "settings.json").write_text('{}')
    assert prepare(new, old) == ["settings.json", "genre_mappings.json"]
    assert (new / "settings.json").stat().st_mode & 0o777 == 0o600
    (new / "genre_mappings.json").write_text('{"labels": {}}')
    assert prepare(new, old) == []                      # mise à jour : rien n'est écrasé
    assert (new / "genre_mappings.json").read_text() == '{"labels": {}}'
    assert (old / "genre_mappings.json").exists()


def test_first_installation_creates_empty_mappings(tmp_path):
    from userdata import prepare
    prepare(tmp_path / "config", tmp_path / "absent")
    assert '"artists"' in (tmp_path / "config" / "genre_mappings.json").read_text()
