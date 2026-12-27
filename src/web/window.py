"""Fenêtre native (pywebview) autour de la page."""
import sys
from pathlib import Path

import webview
from webview.dom import DOMEventHandler

from config import API_CONFIG_FILE, API_KEYS_FILE, CACHE_FILE, I18N_DIR, LOGS_DIR, SETTINGS_FILE, WORK_FILE
from settings import Settings
from web.controller import Controller

HERE = Path(__file__).parent


def page() -> str:
    """Une seule page autonome : aucun serveur ni fichier externe."""
    read = lambda name: (HERE / name).read_text(encoding='utf-8')
    return (read('index.html').replace('/*STYLE*/', read('style.css'))
            .replace('/*SCRIPT*/', read('app.js')))


def create(controller_options: dict = None):
    holder = {}

    def choose_folder():
        chosen = holder['window'].create_file_dialog(webview.FileDialog.FOLDER)
        return chosen[0] if chosen else None

    def choose_file():
        chosen = holder['window'].create_file_dialog(
            webview.FileDialog.OPEN, file_types=('JSON (*.json)',))
        return chosen[0] if chosen else None

    def choose_mapping(save_as=None):
        if save_as:
            chosen = holder['window'].create_file_dialog(
                webview.FileDialog.SAVE, save_filename=save_as)
        else:
            chosen = holder['window'].create_file_dialog(
                webview.FileDialog.OPEN, file_types=('Mapping (*.json;*.xml)',))
        if not chosen:
            return None
        # selon la plateforme : un chemin, ou une liste de chemins
        return str(chosen[0] if isinstance(chosen, (tuple, list)) else chosen)

    def apply_theme(theme):
        """Accorde la barre de titre macOS avec la page."""
        if sys.platform == 'darwin' and theme and holder['window'].native:
            import AppKit
            from PyObjCTools import AppHelper
            name = AppKit.NSAppearanceNameDarkAqua if theme == 'dark' else AppKit.NSAppearanceNameAqua
            AppHelper.callAfter(holder['window'].native.setAppearance_,
                                AppKit.NSAppearance.appearanceNamed_(name))

    options = dict(controller_options or {})
    settings = options.pop('settings', None) or Settings(SETTINGS_FILE, API_CONFIG_FILE, API_KEYS_FILE)
    options.setdefault('cache_file', CACHE_FILE)
    options.setdefault('logs_dir', LOGS_DIR)
    options.setdefault('work_file', WORK_FILE)
    controller = Controller(settings, I18N_DIR, choose_folder=choose_folder,
                            apply_theme=apply_theme,
                            choose_file=choose_file, choose_mapping=choose_mapping,
                            **options)
    window = holder['window'] = webview.create_window(
        "AMTU - Apple Music Tag Updater MP3", html=page(), js_api=controller,
        width=1080, height=720, min_size=(900, 560))

    def on_drop(event):
        files = event.get('dataTransfer', {}).get('files', [])
        if files and files[0].get('pywebviewFullPath'):
            controller.set_directory(files[0]['pywebviewFullPath'])

    def bind():
        events = window.dom.document.events
        for name in ('dragenter', 'dragover'):
            setattr(events, name, getattr(events, name) + DOMEventHandler(
                lambda event: None, prevent_default=True, debounce=500))
        events.drop += DOMEventHandler(on_drop, prevent_default=True)

    window.events.loaded += bind
    window.events.shown += lambda: apply_theme(settings.data['theme'])
    return window, controller


def run():
    window, controller = create()
    webview.start(controller.refresh)      # connexion des services dès l'ouverture
