import time

from mutagen.id3 import ID3, TALB, TIT2, TPE1, TPE2

from config import I18N_DIR
from models import TrackMetadata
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
    assert [(r['label'], r['status']) for r in state['results']] == [('Vision', 'found')]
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


def test_edit_rows_from_the_table(tmp_path):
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
    app.refresh()
    wait(lambda: not app.get_state()['connecting'])
    app.set_directory(str(folder))
    app.start()
    wait(lambda: not app.get_state()['processing'])
    state = app.get_state()
    row, = state['results']
    assert 'files' not in row and row['catalog'] == ''

    edits = {str(row['id']): {'artist': 'NOISIA', 'catalog': ' VSN001 ', 'label': '', 'x': 'y'}}
    assert app.save_edits(edits, state['run']) == {'saved': [str(row['id'])], 'error': ''}
    first, second = ID3(folder / '0.mp3'), ID3(folder / '1.mp3')
    assert str(first['TPE1']) == 'NOISIA' and str(second['TPE1']) == 'Noisia feat. Foreign Beggars'
    assert str(second['TPE2']) == 'NOISIA' and str(second['GRP1']) == 'VSN001'
    assert 'TCOM' not in first
    assert app.get_state()['results'][0]['catalog'] == 'VSN001'

    refused = app.save_edits({'0': {'album': ''}}, state['run'])
    assert refused['saved'] == [] and refused['error']
    assert app.save_edits({'-1': {'album': 'z'}}, state['run'])['saved'] == []
    assert app.save_edits(edits, state['run'] - 1)['saved'] == []
    assert str(ID3(folder / '0.mp3')['TALB']) == 'Album'
