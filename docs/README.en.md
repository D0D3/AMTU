# AMTU (Apple Music Tag Updater)

[Version en français](../README.md) | [English version](README.en.md) | [Versione italiana](README.it.md) | [Versión española](README.es.md) | [Versão em português](README.pt.md) | [Deutsch Version](README.de.md)

AMTU is a Python graphical tool that updates MP3 tags from several music data sources (MusicBrainz, Discogs, iTunes) to better organise your Apple Music library.

⚠️ **Important**: this tool is only meant for MP3 files you legally own (bought or downloaded). It does not work with streamed or subscription tracks. It writes directly into your files: try it on a copy first.

## 🌟 Main features

- Label (stored in the Composer field), catalog number (Grouping), genre and album artist
- Removes the "- Single" suffix from album names
- Option to keep fields that are already filled; your genre rules still take priority
- Search on MusicBrainz, Discogs and iTunes, grouped by album/EP
- Beatport and Spotify search links for checking or completing by hand
- Sidebar and table views, light and dark themes, drag & drop
- Logs and CSV export

## 🌍 Languages

French, English, Italian, Spanish, Portuguese and German. Pick one at the top of the window (FR, EN…): the interface and the built-in guide change at once, and the choice is remembered.

## 🔧 Requirements

- Python 3.12 (tested version), on macOS
- The following Python libraries:
  - pywebview
  - mutagen
  - python3-discogs-client
  - musicbrainzngs
  - requests

## 📦 Installation and API setup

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

- **MusicBrainz**: no setup (enabled by default)
- **iTunes Search**: free, no key; the label comes from the ℗ notice, used when MusicBrainz and Discogs fail. Its genre is never used.
- **Discogs** [(create a token)](https://www.discogs.com/settings/developers): create an account, open the developer settings and generate a personal token.
- **Beatport** and **Spotify**: their APIs are not used; only search links are offered.

4. Enter your keys in the app with **API settings** (connection test included). They are saved in `config/settings.json`, readable only by you. Old `api_keys.json` and `set_api_config.json` files are imported on first launch.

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
   - Click a column heading to sort. Double-click a cell to edit it, then "Save changes": the value is written to every file of the album.

Search results are cached in `config/cache.json` (90 days, 3 days for "not found"). Delete this file to search everything again.

### macOS icon
```bash
./tools/installer_app.sh
```
Creates `AMTU.app` in `~/Applications`: open it from Spotlight or Launchpad and drag it to the Dock. It stays linked to the project folder; run the script again if you move it.

## 📝 Logs and reports

- `error_log.csv`: errors
- `not_found_log.csv`: files not found
- **Export Logs** writes a timestamped log to the `logs/` folder

## ⚙️ Genre rules

Click **Edit Genres**, choose the Genres, Labels or Artists tab, add, edit or delete rules, then save. These rules override any other genre.

## 📁 Configuration files

- `config/settings.json`: settings and API keys
- `config/cache.json`: search cache
- `i18n/`: translations
- `config/genre_mappings.json`: genre rules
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

## 🤝 Contributing

Contributions are welcome: fork the project, create a branch, commit, push and open a pull request.

## 📄 License

MIT License. See [LICENSE](../LICENSE).
