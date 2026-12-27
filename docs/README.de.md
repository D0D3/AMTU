# AMTU (Apple Music Tag Updater)

[Version en français](../README.md) | [English version](README.en.md) | [Versione italiana](README.it.md) | [Versión española](README.es.md) | [Versão em português](README.pt.md) | [Deutsch Version](README.de.md)

AMTU ist ein grafisches Python-Werkzeug, das MP3-Tags aus mehreren Musikdatenquellen (MusicBrainz, Discogs, iTunes) aktualisiert, um Ihre Apple-Music-Mediathek besser zu ordnen.

⚠️ **Wichtig**: Das Werkzeug ist nur für MP3-Dateien gedacht, die Sie legal besitzen (gekauft oder heruntergeladen). Es funktioniert nicht mit gestreamten Titeln oder Abo-Titeln. Es schreibt direkt in Ihre Dateien: Testen Sie zuerst mit einer Kopie.

## 🌟 Hauptfunktionen

- Label (Feld Komponist), Katalognummer (Gruppierung), Genre und Albuminterpret
- Entfernt „- Single“ erst, wenn die Katalognummer bekannt ist; sie muss zur selben Veröffentlichung gehören (Single, EP oder Album)
- Option, bereits ausgefüllte Felder zu behalten; Ihre Genre-Regeln haben trotzdem Vorrang
- Suche bei MusicBrainz, Discogs und iTunes, gruppiert nach Album/EP
- Suchlinks zu Beatport und Spotify zum Prüfen oder Ergänzen
- Seitenleisten- und Tabellenansicht, helles und dunkles Design, Drag & Drop
- Protokolle und CSV-Export

## 🌍 Sprachen

Französisch, Englisch, Italienisch, Spanisch, Portugiesisch und Deutsch. Wählen Sie oben im Fenster (FR, DE…): Oberfläche und integrierte Anleitung wechseln sofort, die Wahl wird gespeichert.

## 🔧 Voraussetzungen

> **Windows und Linux:** noch nicht unterstützt. Der Installer ist nur für macOS, und die App wurde nur unter macOS getestet.

- Python 3.10+ (3.12), unter macOS
- Folgende Python-Bibliotheken:
  - pywebview
  - mutagen
  - python3-discogs-client
  - musicbrainzngs
  - requests

## 📦 Installation und API-Einrichtung

### Installieren oder aktualisieren (macOS)

1. Installieren Sie Python 3.10 oder neuer ([python.org](https://www.python.org/downloads/), getestet mit 3.12).
2. Laden Sie aus dem [neuesten Release](https://github.com/D0D3/AMTU/releases/latest) `AMTU-vX.Y.Z.zip` und `AMTU-vX.Y.Z.zip.sha256` in denselben Ordner.
3. Prüfen Sie die Datei im Terminal (die Antwort muss auf `OK` enden):
   ```bash
   cd ~/Downloads
   shasum -a 256 -c AMTU-vX.Y.Z.zip.sha256
   ```
   Die Prüfsumme erkennt beschädigte oder veränderte Downloads. Um zusätzlich zu prüfen, dass die Datei aus diesem Repository stammt ([GitHub CLI](https://cli.github.com)):
   ```bash
   gh attestation verify AMTU-vX.Y.Z.zip --repo D0D3/AMTU
   ```
4. Entpacken und **Installer AMTU.command** doppelklicken. Beim ersten Mal blockiert macOS die Datei eventuell: **Systemeinstellungen → Datenschutz & Sicherheit → Dennoch öffnen**. Die Bibliotheken werden geladen und `AMTU.app` in `/Applications` erstellt.

**Aktualisieren:** dieselben Schritte mit dem neuen Release. Das Programm wird ersetzt; Einstellungen, Schlüssel, Genre-Regeln und Cache bleiben erhalten.

**Ihre Daten** liegen in `~/Library/Application Support/AMTU/config` (im Finder: ⌘⇧G). Wenn Sie AMTU aus einem geklonten Ordner genutzt haben, starten Sie es einmal: Die Dateien aus `config/` werden dorthin kopiert, ohne etwas zu ersetzen.

**Deinstallieren:** `/Applications/AMTU.app` und `~/Library/Application Support/AMTU` löschen (einschließlich Ihrer Daten).

### Aus dem Quellcode (Entwicklung)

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

- **MusicBrainz**: ohne Schlüssel (standardmäßig aktiv). Tragen Sie in den **API-Einstellungen** einen Kontakt (E-Mail oder Website) ein: MusicBrainz verlangt ihn
- **iTunes Search**: kostenlos, ohne Schlüssel; das Label stammt aus dem ℗-Vermerk und wird genutzt, wenn MusicBrainz und Discogs nichts finden. Das Genre wird nie übernommen.
- **Discogs** [(Token erstellen)](https://www.discogs.com/settings/developers): Konto anlegen, Entwicklereinstellungen öffnen und ein persönliches Token erzeugen.
- **Beatport** und **Spotify**: Ihre APIs werden nicht genutzt; es gibt nur Suchlinks.

4. Geben Sie Ihre Schlüssel in der App unter **API-Einstellungen** ein (mit Verbindungstest). Sie werden in `~/Library/Application Support/AMTU/config/settings.json` gespeichert, nur für Sie lesbar. Alte Dateien `api_keys.json` und `set_api_config.json` werden beim ersten Start übernommen.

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
   - Die Tabelle listet jeden Titel, sobald der Ordner gewählt ist. Nach der Verarbeitung: ✓ wenn die Katalognummer bekannt ist, sonst ✗ (Links in der Spalte Alternativen). Klicken Sie auf eine Spaltenüberschrift zum Sortieren. Doppelklicken Sie auf eine Zelle zum Bearbeiten, dann „Änderungen speichern“: Nur diese Datei wird geändert. Die Spalte Quelle öffnet die verwendete Seite; beim Überfahren des Symbols werden die übernommenen Daten angezeigt.

Suchergebnisse werden in `~/Library/Application Support/AMTU/config/cache.json` zwischengespeichert (90 Tage, 3 Tage für „nicht gefunden“). Löschen Sie die Datei, um alles neu zu suchen.

### Symbol unter macOS
```bash
./tools/installer_app.sh
```
Erstellt `AMTU.app` in `/Applications`: Öffnen Sie sie über Spotlight oder Launchpad und ziehen Sie sie ins Dock. Sie bleibt mit dem Projektordner verknüpft; führen Sie das Skript erneut aus, wenn Sie ihn verschieben.

## 📝 Protokolle und Berichte

- `error_log.csv`: Fehler
- `not_found_log.csv`: nicht gefundene Dateien
- **Logs exportieren** schreibt ein Protokoll mit Zeitstempel in den Ordner `~/Library/Application Support/AMTU/logs/`

## ⚙️ Genre-Regeln

Klicken Sie auf **Genres bearbeiten**, wählen Sie den Reiter Genres, Labels oder Interpreten, fügen Sie Regeln hinzu, ändern oder löschen Sie sie und speichern Sie. Diese Regeln haben Vorrang vor jedem anderen Genre.

## 📁 Konfigurationsdateien

`~/Library/Application Support/AMTU/config/` :

- `settings.json`: Einstellungen und API-Schlüssel
- `cache.json`: Such-Cache
- `i18n/`: Übersetzungen
- `genre_mappings.json`: Genre-Regeln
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

### Eine Version veröffentlichen
Ein gepushtes `v…`-Tag startet die Tests und veröffentlicht das Release (Archiv, SHA256-Prüfsumme, Herkunftsnachweis):
```bash
git tag v1.2.0 && git push origin v1.2.0
```

## 🤝 Mitwirken

Beiträge sind willkommen: Projekt forken, Branch anlegen, committen, pushen und eine Pull Request öffnen.

## 📄 Lizenz

MIT-Lizenz. Siehe [LICENSE](../LICENSE).
