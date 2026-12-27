# AMTU (Apple Music Tag Updater)

[Version en français](../README.md) | [English version](README.en.md) | [Versione italiana](README.it.md) | [Versión española](README.es.md) | [Versão em português](README.pt.md) | [Deutsch Version](README.de.md)

AMTU is a Python graphical tool that updates MP3 tags from several music data sources (MusicBrainz, Discogs, iTunes) to better organise your Apple Music library.

⚠️ **Important**: this tool is only meant for MP3 files you legally own (bought or downloaded). It does not work with streamed or subscription tracks. It writes directly into your files: try it on a copy first.

## 🌟 Main features

- Label (stored in the Composer field), catalog number (Grouping), genre and album artist
- Removes "- Single" only once the catalog number is known; the catalog must come from the same release (single, EP or album)
- Option to keep fields that are already filled; your genre rules still take priority
- Search on MusicBrainz, Discogs and iTunes, grouped by album/EP
- Beatport and Spotify search links for checking or completing by hand
- Sidebar and table views, light and dark themes, drag & drop
- Logs and CSV export

## 🌍 Languages

French, English, Italian, Spanish, Portuguese and German. Pick one at the top of the window (FR, EN…): the interface and the built-in guide change at once, and the choice is remembered.

## 🔧 Requirements

> **Windows and Linux:** not supported yet. The installer is for macOS only and the app has only been tested on macOS.

- Python 3.10+ (3.12), on macOS
- The following Python libraries:
  - pywebview
  - mutagen
  - python3-discogs-client
  - musicbrainzngs
  - requests

## 📦 Installation and API setup

### Install or update (macOS)

1. Install Python 3.10 or later ([python.org](https://www.python.org/downloads/), tested with 3.12).
2. From the [latest release](https://github.com/D0D3/AMTU/releases/latest), download `AMTU-vX.Y.Z.zip` and `AMTU-vX.Y.Z.zip.sha256` into the same folder.
3. Check the file in Terminal (the answer must end with `OK`):
   ```bash
   cd ~/Downloads
   shasum -a 256 -c AMTU-vX.Y.Z.zip.sha256
   ```
   The checksum detects a damaged or altered download. To also check that it was built by this repository ([GitHub CLI](https://cli.github.com)):
   ```bash
   gh attestation verify AMTU-vX.Y.Z.zip --repo D0D3/AMTU
   ```
4. Unzip, then double-click **Installer AMTU.command**. The first time, macOS may block it: **System Settings → Privacy & Security → Open Anyway**. The libraries are downloaded and `AMTU.app` is created in `/Applications`.

**Updating:** same steps with the new release. The program is replaced; your settings, keys, genre rules and cache are kept.

**Your data** is in `~/Library/Application Support/AMTU/config` (in Finder: ⌘⇧G). If you used AMTU from a cloned folder, start it once: its `config/` files are copied there, without replacing anything.

**Uninstall:** delete `/Applications/AMTU.app` and `~/Library/Application Support/AMTU` (your data included).

### From source (development)

1. Clone the repository:
```bash
git clone https://github.com/D0D3/AMTU.git
cd AMTU
```

2. Install the dependencies:
```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

3. APIs:

- **MusicBrainz**: no key (enabled by default). Enter a contact (email or website) in **API settings**: MusicBrainz asks for it to identify users
- **iTunes Search**: free, no key; the label comes from the ℗ notice, used when MusicBrainz and Discogs fail. Its genre is never used.
- **Discogs** [(create a token)](https://www.discogs.com/settings/developers): create an account, open the developer settings and generate a personal token.
- **Beatport** and **Spotify**: their APIs are not used; only search links are offered.

4. Enter your keys in the app with **API settings** (connection test included). They are saved in `~/Library/Application Support/AMTU/config/settings.json`, readable only by you. Old `api_keys.json` and `set_api_config.json` files are imported on first launch.

## 🚀 Usage

The **?** button in the app opens a user guide in the selected language.

1. Start the program:
```bash
python main.py
```

2. In the window:

   - Click a service to enable or disable it (green = active, orange = problem, red = disabled); ↻ reconnects. For Discogs, enter the token, then enable the service
   - Click **Browse** or drop a folder
   - Keep "Do not change fields already filled" ticked to only complete empty fields
   - Click **Start Processing** (bottom right); "Show log" opens the log
   - The two icons switch between sidebar and table view; ☾ / ☀ switches the theme
   - The table lists every track as soon as you pick the folder. After processing: ✓ if the catalog number is known, ✗ otherwise (use the links in the Alternatives column). Click a column heading to sort. Double-click a cell to edit it, then "Save changes": only that file is changed. The Source column opens the page used; hover over the icon to see which data was taken.

Search results are cached in `~/Library/Application Support/AMTU/config/cache.json` (90 days, 3 days for "not found"). Delete this file to search everything again.

### macOS icon
```bash
./tools/installer_app.sh
```
Creates `AMTU.app` in `/Applications`: open it from Spotlight or Launchpad and drag it to the Dock. It stays linked to the project folder; run the script again if you move it.

## 📝 Logs and reports

- `error_log.csv`: errors
- `not_found_log.csv`: files not found
- **Export Logs** writes a timestamped log to the `~/Library/Application Support/AMTU/logs/` folder

## ⚙️ Genre rules

Click **Edit Genres**, choose the Genres, Labels or Artists tab, add, edit or delete rules, then save. These rules override any other genre.

## 📁 Configuration files

`~/Library/Application Support/AMTU/config/` :

- `settings.json`: settings and API keys
- `cache.json`: search cache
- `i18n/`: translations
- `genre_mappings.json`: genre rules
  ```json
  {
    "genres": { "dnb": "Drum & Bass", "jungle": "Drum & Bass" },
    "labels": { "hospital records": "Drum & Bass" },
    "artists": { "netsky": "Drum & Bass" }
  }
  ```

## 🔨 For developers

`main.py` (entry point), `src/web/` (interface), `src/services/` (MusicBrainz, Discogs, iTunes), `src/processor.py` (scan and search), `src/tagging.py` (ID3), `src/matching.py`, `src/cache.py`, `src/settings.py`, `src/genre_manager.py`, `src/models.py`. Tests:

```bash
pip install -r requirements-dev.txt
python -m pytest
```

### Publishing a version
Pushing a `v…` tag runs the tests, then publishes the release (archive, SHA256 checksum, provenance attestation):
```bash
git tag v1.2.0 && git push origin v1.2.0
```

## 🤝 Contributing

Contributions are welcome: fork the project, create a branch, commit, push and open a pull request.

## 📄 License

MIT License. See [LICENSE](../LICENSE).
