# AMTU (Apple Music Tag Updater)

[Version en français](../README.md) | [English version](README.en.md) | [Versione italiana](README.it.md) | [Versión española](README.es.md) | [Versão em português](README.pt.md) | [Deutsch Version](README.de.md)

AMTU ist ein grafisches Python-Werkzeug, das MP3-Tags aus mehreren Musikdatenquellen (MusicBrainz, Discogs, iTunes) aktualisiert, um Ihre Apple-Music-Mediathek besser zu ordnen.

⚠️ **Wichtig**: Das Werkzeug ist nur für MP3-Dateien gedacht, die Sie legal besitzen (gekauft oder heruntergeladen). Es funktioniert nicht mit gestreamten Titeln oder Abo-Titeln. Es schreibt direkt in Ihre Dateien: Testen Sie zuerst mit einer Kopie.

## 🌟 Hauptfunktionen

- Label (Feld Komponist), Katalognummer (Gruppierung), Genre und Albuminterpret
- Entfernt den Zusatz „- Single“ aus Albumnamen
- Option, bereits ausgefüllte Felder zu behalten; Ihre Genre-Regeln haben trotzdem Vorrang
- Suche bei MusicBrainz, Discogs und iTunes, gruppiert nach Album/EP
- Suchlinks zu Beatport und Spotify zum Prüfen oder Ergänzen
- Seitenleisten- und Tabellenansicht, helles und dunkles Design, Drag & Drop
- Protokolle und CSV-Export

## 🌍 Sprachen

Französisch, Englisch, Italienisch, Spanisch, Portugiesisch und Deutsch. Wählen Sie oben im Fenster (FR, DE…): Oberfläche und integrierte Anleitung wechseln sofort, die Wahl wird gespeichert.

## 🔧 Voraussetzungen

- Python 3.12 (getestete Version), unter macOS
- Folgende Python-Bibliotheken:
  - pywebview
  - mutagen
  - python3-discogs-client
  - musicbrainzngs
  - requests

## 📦 Installation und API-Einrichtung

1. Repository klonen:
```bash
git clone https://github.com/D0D3/AMTU.git
cd AMTU
```

2. Abhängigkeiten installieren:
```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

3. APIs:

- **MusicBrainz**: keine Einrichtung (standardmäßig aktiv)
- **iTunes Search**: kostenlos, ohne Schlüssel; das Label stammt aus dem ℗-Vermerk und wird genutzt, wenn MusicBrainz und Discogs nichts finden. Das Genre wird nie übernommen.
- **Discogs** [(Token erstellen)](https://www.discogs.com/settings/developers): Konto anlegen, Entwicklereinstellungen öffnen und ein persönliches Token erzeugen.
- **Beatport** und **Spotify**: Ihre APIs werden nicht genutzt; es gibt nur Suchlinks.

4. Geben Sie Ihre Schlüssel in der App unter **API-Einstellungen** ein (mit Verbindungstest). Sie werden in `config/settings.json` gespeichert, nur für Sie lesbar. Alte Dateien `api_keys.json` und `set_api_config.json` werden beim ersten Start übernommen.

## 🚀 Verwendung

Die Schaltfläche **?** öffnet eine Anleitung in der gewählten Sprache.

1. Programm starten:
```bash
python main.py
```

2. Im Fenster:

   - Klicken Sie auf einen Dienst, um ihn ein- oder auszuschalten (grün = aktiv, orange = Problem, rot = deaktiviert); ↻ verbindet neu. Für Discogs Token eingeben, dann den Dienst aktivieren
   - **Durchsuchen** anklicken oder einen Ordner ablegen
   - „Bereits ausgefüllte Felder nicht ändern“ angehakt lassen, um nur leere Felder zu ergänzen
   - **Verarbeitung starten** (unten rechts); „Protokoll anzeigen“ öffnet das Protokoll
   - Die zwei Symbole wechseln zwischen Seitenleiste und Tabelle; ☾ / ☀ wechselt das Design
   - Klicken Sie auf eine Spaltenüberschrift zum Sortieren. Doppelklicken Sie auf eine Zelle zum Bearbeiten und dann auf „Änderungen speichern“: Der Wert wird in alle Dateien des Albums geschrieben.

Suchergebnisse werden in `config/cache.json` zwischengespeichert (90 Tage, 3 Tage für „nicht gefunden“). Löschen Sie die Datei, um alles neu zu suchen.

### Symbol unter macOS
```bash
./tools/installer_app.sh
```
Erstellt `AMTU.app` in `~/Applications`: Öffnen Sie sie über Spotlight oder Launchpad und ziehen Sie sie ins Dock. Sie bleibt mit dem Projektordner verknüpft; führen Sie das Skript erneut aus, wenn Sie ihn verschieben.

## 📝 Protokolle und Berichte

- `error_log.csv`: Fehler
- `not_found_log.csv`: nicht gefundene Dateien
- **Logs exportieren** schreibt ein Protokoll mit Zeitstempel in den Ordner `logs/`

## ⚙️ Genre-Regeln

Klicken Sie auf **Genres bearbeiten**, wählen Sie den Reiter Genres, Labels oder Interpreten, fügen Sie Regeln hinzu, ändern oder löschen Sie sie und speichern Sie. Diese Regeln haben Vorrang vor jedem anderen Genre.

## 📁 Konfigurationsdateien

- `config/settings.json`: Einstellungen und API-Schlüssel
- `config/cache.json`: Such-Cache
- `i18n/`: Übersetzungen
- `config/genre_mappings.json`: Genre-Regeln
  ```json
  {
    "genres": { "dnb": "Drum & Bass", "jungle": "Drum & Bass" },
    "labels": { "hospital records": "Drum & Bass" },
    "artists": { "netsky": "Drum & Bass" }
  }
  ```

## 🔨 Für Entwickler

`main.py` (Einstieg), `src/web/` (Oberfläche), `src/services/` (MusicBrainz, Discogs, iTunes), `src/processor.py` (Scan und Suche), `src/tagging.py` (ID3), `src/matching.py`, `src/cache.py`, `src/settings.py`, `src/genre_manager.py`, `src/models.py`. Tests:

```bash
pip install -r requirements-dev.txt
python -m pytest
```

## 🤝 Mitwirken

Beiträge sind willkommen: Projekt forken, Branch anlegen, committen, pushen und eine Pull Request öffnen.

## 📄 Lizenz

MIT-Lizenz. Siehe [LICENSE](../LICENSE).
