import time

from mutagen.id3 import ID3, TALB, TIT2, TPE1, TPE2

from config import I18N_DIR
from models import TrackMetadata
from services.musicbrainz import MusicBrainzService
from settings import Settings
from web.controller import TEXT_KEYS, Controller


class Fake:
    def __init__(self, name):
        self.key = self.name = name

    def test(self):
        pass

    def search(self, query):
        return TrackMetadata(title='t', artist=query.artist, album=query.album,
                             label='Vision', confidence=100, source=self.name)


def wait(condition):
    end = time.time() + 5
    while not condition():
        assert time.time() < end, "délai dépassé"
        time.sleep(0.01)


def controller(tmp_path):
    return Controller(Settings(tmp_path / 's.json'), I18N_DIR, tmp_path / 'c.json',
                      tmp_path / 'logs', builder=lambda name, keys: Fake(name))


def test_texts_are_translated(tmp_path):
    assert [k for k, v in controller(tmp_path).get_texts().items() if k == v] == []
    assert len(TEXT_KEYS) == len(set(TEXT_KEYS))


def test_full_run_through_the_web_controller(tmp_path):
    path = tmp_path / 'music' / '1.mp3'
    path.parent.mkdir()
    path.write_bytes(b'')
    tags = ID3()
    for frame, value in ((TIT2, 'Song'), (TPE1, 'Noisia'), (TALB, 'Album')):
        tags.add(frame(encoding=3, text=[value]))
    tags.save(path)

    app = controller(tmp_path)
    app.refresh()
    wait(lambda: not app.get_state()['connecting'])
    app.set_directory(str(path))            # un fichier déposé désigne son dossier
    app.start()
    wait(lambda: not app.get_state()['processing'])
    state = app.get_state()
    assert [(r['label'], r['status']) for r in state['results']] == [('Vision', 'nocatalog')]
    assert state['percent'] == 100 and str(ID3(path)['TCOM']) == 'Vision'
    assert app.get_state(state['log_next'])['log'] == []
    app.clear()
    assert app.get_state(state['log_next'])['results'] == []


def test_only_search_links_can_be_opened(tmp_path, monkeypatch):
    opened = []
    monkeypatch.setattr('web.controller.webbrowser.open', opened.append)
    app = controller(tmp_path)
    for url in ('file:///etc/passwd', 'https://evil.example', 'https://open.spotify.com/search/a'):
        app.open_url(url)
    assert opened == ['https://open.spotify.com/search/a']


def test_export_logs_writes_journal(tmp_path):
    app = controller(tmp_path)
    app.set_directory(str(tmp_path))
    app.export_logs()
    exported = list((tmp_path / 'logs').glob('processing_log_*.txt'))
    assert len(exported) == 1 and str(tmp_path) in exported[0].read_text(encoding='utf-8')


def test_genre_rules_editing(tmp_path):
    rules_file = tmp_path / 'g.json'
    rules_file.write_text('{"genres": {"dnb": "Drum & Bass"}, "autre": 1}', encoding='utf-8')
    app = controller(tmp_path)
    app._genres_file = rules_file
    rules = app.get_genres()['rules']
    assert rules['genres'] == [['dnb', 'Drum & Bass']] and rules['labels'] == []
    rules['labels'] = [['Critical Music', 'Drum & Bass'], ['', '']]
    assert app.save_genres(rules) == ''
    saved = rules_file.read_text(encoding='utf-8')
    assert '"critical music": "Drum & Bass"' in saved and '"autre": 1' in saved
    rules['genres'] = [['a', 'x'], ['A', 'y']]
    assert 'a' in app.save_genres(rules) and rules_file.read_text(encoding='utf-8') == saved
    rules_file.write_text('{cassé', encoding='utf-8')
    assert 'error' in app.get_genres() and app.save_genres(rules) != ''
    assert rules_file.read_text(encoding='utf-8') == '{cassé'


def test_genre_rules_export_and_import(tmp_path):
    app = controller(tmp_path)
    rules = {'genres': [['DnB', 'Drum & Bass']], 'labels': [['a "b" <c>', 'Électro']],
             'artists': [['', '']]}
    for fmt in ('json', 'xml'):
        target = tmp_path / f'export.{fmt}'
        app._choose_mapping = lambda save_as=None: str(target)
        assert str(target) in app.export_genres(rules, fmt)
        result = app.import_genres({'genres': [['dnb', 'Autre']], 'labels': [],
                                    'artists': [['gardé', 'House']]})
        assert result['rules'] == {'genres': [['dnb', 'Drum & Bass']],
                                   'labels': [['a "b" <c>', 'Électro']],
                                   'artists': [['gardé', 'House']]}
        assert result['message'].startswith('✅ 1 ')


def test_genre_import_refuses_other_files(tmp_path):
    app = controller(tmp_path)
    source = tmp_path / 'x'
    app._choose_mapping = lambda save_as=None: str(source)
    empty = {'genres': [], 'labels': [], 'artists': []}
    for content in ('{cassé', '[]', '{"discogs": {}}', '{"genres": {"a": 1}}', '<a/>', '<mappings>',
                    '{"genres": {"a": "x", "A": "y"}}', '{"labels": {"a": ""}}'):
        source.write_text(content, encoding='utf-8')
        assert 'error' in app.import_genres(empty), content
    app._choose_mapping = lambda save_as=None: None          # fenêtre annulée
    assert app.import_genres(empty) == {} and app.export_genres(empty, 'json') == ''


def test_settings_and_language(tmp_path):
    app = controller(tmp_path)
    assert app.test_service('discogs', {'token': ' abc '}) == ''
    assert app.get_settings()['discogs']['token'] == ''        # un test n'enregistre rien
    assert app.save_settings({'discogs': {'token': ' abc ', 'autre': 'x'}}) == ''
    wait(lambda: not app.get_state()['connecting'])
    saved = Settings(tmp_path / 's.json').data['discogs']
    assert saved == {'token': 'abc', 'consumer_key': '', 'consumer_secret': ''}
    keys = tmp_path / 'k.json'
    keys.write_text('{"discogs": {"token": "zzz"}}')
    app._choose_file = lambda: str(keys)
    assert app.load_keys_file() == {'discogs': {'token': 'zzz'}}
    app.set_language('en')
    assert app.get_texts()['gui.buttons.browse'] == 'Browse'
    for code in app.get_languages():
        app.set_language(code)
        assert [k for k, v in app.get_texts().items() if k == v] == [], code


def test_help_is_translated_in_every_language(tmp_path):
    app = controller(tmp_path)
    for code in app.get_languages():
        app.set_language(code)
        sections = app.get_help()
        assert len(sections) == 7
        assert not any(value.startswith('gui.') for section in sections for value in section), code


def test_tracks_are_listed_then_edited_one_by_one(tmp_path):
    folder = tmp_path / 'music'
    folder.mkdir()
    for number, artist in enumerate(('Noisia', 'Noisia feat. Foreign Beggars')):
        path = folder / f'{number}.mp3'
        path.write_bytes(b'')
        tags = ID3()
        for frame, value in ((TIT2, f'Song {number}'), (TPE1, artist), (TALB, 'Album'),
                             (TPE2, 'Noisia')):
            tags.add(frame(encoding=3, text=[value]))
        tags.save(path)

    app = controller(tmp_path)
    app.set_directory(str(folder))
    listed = app.get_state()
    assert [(r['title'], r['status']) for r in listed['results']] == [
        ('Song 0', 'pending'), ('Song 1', 'pending')]           # avant tout traitement
    assert app.get_state(0, f"{listed['run']}:{listed['revision']}")['results'] is None

    app.refresh()
    wait(lambda: not app.get_state()['connecting'])
    app.start()
    wait(lambda: not app.get_state()['processing'])
    state = app.get_state()
    assert [r['status'] for r in state['results']] == ['nocatalog', 'nocatalog']

    edits = {'0': {'artist': 'NOISIA', 'catalog': ' VSN001 ', 'label': '', 'x': 'y'}}
    assert app.save_edits(edits, state['run']) == {'saved': ['0'], 'error': ''}
    first, second = ID3(folder / '0.mp3'), ID3(folder / '1.mp3')
    assert str(first['TPE1']) == 'NOISIA' and str(first['TPE2']) == 'NOISIA'
    assert str(first['GRP1']) == 'VSN001' and 'TCOM' not in first
    assert str(second['TPE1']) == 'Noisia feat. Foreign Beggars' and 'GRP1' not in second
    assert app.get_state()['results'][0]['status'] == 'complete'

    refused = app.save_edits({'0': {'album': ''}}, state['run'])
    assert refused['saved'] == [] and refused['error']
    assert app.save_edits({'-1': {'album': 'z'}}, state['run'])['saved'] == []
    assert app.save_edits(edits, state['run'] - 1)['saved'] == []
    assert str(ID3(folder / '0.mp3')['TALB']) == 'Album'


def test_musicbrainz_contact_is_per_user(tmp_path):
    sent = []
    client = type('C', (), {'set_useragent': lambda self, *a: sent.append(a)})()
    MusicBrainzService(client)
    MusicBrainzService(client, contact=' me@example.org (x)\r\nX-Evil: 1 ')
    assert sent[0] == ('AMTU', '1.1', None)
    assert sent[1][2] == 'me@example.org x X-Evil: 1'        # une seule ligne
    app = controller(tmp_path)
    assert app.get_settings()['musicbrainz'] == {'contact': ''}
    assert app.save_settings({'musicbrainz': {'contact': ' me@example.org '}}) == ''
    wait(lambda: not app.get_state()['connecting'])
    assert Settings(tmp_path / 's.json').data['musicbrainz']['contact'] == 'me@example.org'


def test_work_table_keeps_verified_rows_and_manual_values(tmp_path):
    folder = tmp_path / 'music'
    folder.mkdir()
    for number, album in enumerate(('Album', 'Album - Single', 'Album')):
        path = folder / f'{number}.mp3'
        path.write_bytes(b'')
        tags = ID3()
        for frame, value in ((TIT2, f'Song {number}'), (TPE1, 'Noisia'), (TALB, album)):
            tags.add(frame(encoding=3, text=[value]))
        tags.save(path)

    def open_app():
        return Controller(Settings(tmp_path / 's.json'), I18N_DIR, tmp_path / 'c.json',
                          tmp_path / 'logs', builder=lambda name, keys: Fake(name),
                          work_file=tmp_path / 'work.db')

    app = open_app()
    assert app.get_state()['resume'] is None
    app.set_directory(str(folder))
    state = app.get_state()
    assert len({r['group'] for r in state['results']}) == 1      # le single rejoint l'album
    assert [r['single'] for r in state['results']] == [False, True, False]
    app.set_verified([0], True, state['run'])
    assert app.save_edits({'1': {'label': ''}}, state['run'])['saved'] == ['1']
    assert app.save_edits({'2': {'label': 'Mine'}}, state['run'])['saved'] == ['2']

    again = open_app()                                           # réouverture
    assert again.get_state()['resume'] == {'directory': str(folder), 'total': 3, 'verified': 1}
    again.resume_session()
    assert [r['verified'] for r in again.get_state()['results']] == [True, False, False]
    again._settings.data['keep_existing'] = False               # même en écrasement
    again.refresh()
    wait(lambda: not again.get_state()['connecting'])
    before = (folder / '0.mp3').read_bytes()
    again.start()
    wait(lambda: not again.get_state()['processing'])
    assert (folder / '0.mp3').read_bytes() == before             # ligne vérifiée intacte
    assert 'TCOM' not in ID3(folder / '1.mp3')                   # vidé à la main
    assert str(ID3(folder / '2.mp3')['TCOM']) == 'Mine'
    assert again.get_state()['percent'] == 100

    again.new_session()
    assert again.get_state()['results'] == [] and open_app().get_state()['resume'] is None


def test_rows_being_searched_are_flagged(tmp_path):
    path = tmp_path / 'music' / '1.mp3'
    path.parent.mkdir()
    path.write_bytes(b'')
    tags = ID3()
    for frame, value in ((TIT2, 'Song'), (TPE1, 'Noisia'), (TALB, 'Album')):
        tags.add(frame(encoding=3, text=[value]))
    tags.save(path)
    seen = []

    class Watching(Fake):
        def search(self, query):
            seen.append(app.get_state()['results'][0].get('busy'))
            return super().search(query)

    app = Controller(Settings(tmp_path / 's.json'), I18N_DIR, tmp_path / 'c.json',
                     tmp_path / 'logs', builder=lambda name, keys: Watching(name))
    app.refresh()
    wait(lambda: not app.get_state()['connecting'])
    app.set_directory(str(path))
    app.start()
    wait(lambda: not app.get_state()['processing'])
    assert seen and all(seen)
    assert not app.get_state()['results'][0]['busy']
