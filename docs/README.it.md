# AMTU (Apple Music Tag Updater)

[Version en français](../README.md) | [English version](README.en.md) | [Versione italiana](README.it.md) | [Versión española](README.es.md) | [Versão em português](README.pt.md) | [Deutsch Version](README.de.md)

AMTU è uno strumento grafico in Python che aggiorna i tag dei file MP3 da diverse fonti musicali (MusicBrainz, Discogs, iTunes) per organizzare meglio la libreria di Apple Music.

⚠️ **Importante**: lo strumento è destinato solo ai file MP3 che possedete legalmente (acquistati o scaricati). Non funziona con brani in streaming o in abbonamento. Scrive direttamente nei file: provate prima su una copia.

## 🌟 Funzioni principali

- Etichetta (campo Compositore), numero di catalogo (Raggruppamento), genere e artista dell’album
- Toglie «- Single» solo quando il numero di catalogo è noto; deve provenire dalla stessa pubblicazione (singolo, EP o album)
- Opzione per conservare i campi già compilati; le vostre regole sui generi restano prioritarie
- Ricerca su MusicBrainz, Discogs e iTunes, raggruppata per album/EP
- Link di ricerca su Beatport e Spotify per controllare o completare a mano
- Viste con barra laterale e a tabella, tema chiaro o scuro, trascinamento
- Registri ed esportazione CSV

## 🌍 Lingue

Francese, inglese, italiano, spagnolo, portoghese e tedesco. Scegliete in alto nella finestra (FR, IT…): interfaccia e guida integrata cambiano subito e la scelta viene ricordata.

## 🔧 Requisiti

> **Windows e Linux:** non ancora supportati. L’installer è solo per macOS e l’applicazione è stata testata solo su macOS.

- Python 3.10+ (3.12), su macOS
- Le seguenti librerie Python:
  - pywebview
  - mutagen
  - python3-discogs-client
  - musicbrainzngs
  - requests

## 📦 Installazione e configurazione delle API

### Installare o aggiornare (macOS)

1. Installate Python 3.10 o successivo ([python.org](https://www.python.org/downloads/), testato con 3.12).
2. Dall’[ultima release](https://github.com/D0D3/AMTU/releases/latest) scaricate `AMTU-vX.Y.Z.zip` e `AMTU-vX.Y.Z.zip.sha256` nella stessa cartella.
3. Verificate il file nel Terminale (la risposta deve terminare con `OK`):
   ```bash
   cd ~/Downloads
   shasum -a 256 -c AMTU-vX.Y.Z.zip.sha256
   ```
   Il checksum rileva un download danneggiato o alterato. Per verificare anche che sia stato creato da questo repository ([GitHub CLI](https://cli.github.com)):
   ```bash
   gh attestation verify AMTU-vX.Y.Z.zip --repo D0D3/AMTU
   ```
4. Decomprimete e fate doppio clic su **Installer AMTU.command**. La prima volta macOS può bloccarlo: **Impostazioni di Sistema → Privacy e sicurezza → Apri comunque**. Le librerie vengono scaricate e `AMTU.app` è creata in `/Applications`.

**Aggiornamento:** stessi passaggi con la nuova release. Il programma viene sostituito; impostazioni, chiavi, regole sui generi e cache restano.

**I vostri dati** sono in `~/Library/Application Support/AMTU/config` (nel Finder: ⌘⇧G). Se usavate AMTU da una cartella clonata, avviatelo una volta: i file di `config/` vengono copiati lì senza sostituire nulla.

**Disinstallare:** eliminate `/Applications/AMTU.app` e `~/Library/Application Support/AMTU` (dati compresi).

### Dai sorgenti (sviluppo)

1. Clonate il repository:
```bash
git clone https://github.com/D0D3/AMTU.git
cd AMTU
```

2. Installate le dipendenze:
```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

3. API:

- **MusicBrainz**: senza chiave (attivo per impostazione predefinita). Indicate un contatto (e-mail o sito) in **Impostazioni API**: MusicBrainz lo richiede
- **iTunes Search**: gratuito, senza chiave; l’etichetta viene dalla dicitura ℗ ed è usata se MusicBrainz e Discogs non trovano nulla. Il suo genere non viene mai usato.
- **Discogs** [(creare un token)](https://www.discogs.com/settings/developers): create un account, aprite le impostazioni sviluppatore e generate un token personale.
- **Beatport** e **Spotify**: le loro API non sono usate; vengono offerti solo link di ricerca.

4. Inserite le chiavi nell’applicazione con **Impostazioni API** (prova di connessione inclusa). Sono salvate in `~/Library/Application Support/AMTU/config/settings.json`, leggibile solo da voi. I vecchi `api_keys.json` e `set_api_config.json` vengono importati al primo avvio.

## 🚀 Utilizzo

Il pulsante **?** apre una guida nella lingua scelta.

1. Avviate il programma:
```bash
python main.py
```

2. Nella finestra:

   - Fate clic su un servizio per attivarlo o disattivarlo (verde = attivo, arancione = problema, rosso = disattivato); ↻ riconnette. Per Discogs inserite il token, poi attivate il servizio
   - Fate clic su **Sfoglia** o trascinate una cartella
   - Lasciate spuntato «Non modificare i campi già compilati» per completare solo quelli vuoti
   - Fate clic su **Avvia elaborazione** (in basso a destra); «Mostra log» apre il registro
   - Le due icone passano da barra laterale a tabella; ☾ / ☀ cambia tema
   - La tabella elenca ogni brano appena scelta la cartella. Dopo l’elaborazione: ✓ se il numero di catalogo è noto, ✗ altrimenti (link della colonna Alternative). Fate clic su una colonna per ordinare. Doppio clic su una cella per modificarla, poi «Salva modifiche»: cambia solo quel file. La colonna Fonte apre la scheda utilizzata; passa il cursore sull’icona per vedere i dati ripresi.

Le ricerche sono memorizzate in `~/Library/Application Support/AMTU/config/cache.json` (90 giorni, 3 giorni per i «non trovati»). Eliminate il file per cercare di nuovo tutto.

### Icona su macOS
```bash
./tools/installer_app.sh
```
Crea `AMTU.app` in `/Applications`: apritela da Spotlight o Launchpad e trascinatela nel Dock. Resta collegata alla cartella del progetto; rilanciate lo script se la spostate.

## 📝 Registri e rapporti

- `error_log.csv`: errori
- `not_found_log.csv`: file non trovati
- **Esporta log** scrive un registro con data e ora nella cartella `~/Library/Application Support/AMTU/logs/`

## ⚙️ Regole sui generi

Fate clic su **Modifica Generi**, scegliete la scheda Generi, Etichette o Artisti, aggiungete, modificate o eliminate regole e salvate. Queste regole prevalgono su qualsiasi altro genere.

## 📁 File di configurazione

`~/Library/Application Support/AMTU/config/` :

- `settings.json`: impostazioni e chiavi API
- `cache.json`: cache delle ricerche
- `i18n/`: traduzioni
- `genre_mappings.json`: regole sui generi
  ```json
  {
    "genres": { "dnb": "Drum & Bass", "jungle": "Drum & Bass" },
    "labels": { "hospital records": "Drum & Bass" },
    "artists": { "netsky": "Drum & Bass" }
  }
  ```

## 🔨 Per gli sviluppatori

`main.py` (avvio), `src/web/` (interfaccia), `src/services/` (MusicBrainz, Discogs, iTunes), `src/processor.py` (scansione e ricerca), `src/tagging.py` (ID3), `src/matching.py`, `src/cache.py`, `src/settings.py`, `src/genre_manager.py`, `src/models.py`. Test:

```bash
pip install -r requirements-dev.txt
python -m pytest
```

### Pubblicare una versione
L’invio di un tag `v…` esegue i test e pubblica la release (archivio, checksum SHA256, attestazione di provenienza):
```bash
git tag v1.2.0 && git push origin v1.2.0
```

## 🤝 Contribuire

I contributi sono benvenuti: fate un fork, create un ramo, fate commit, push e aprite una pull request.

## 📄 Licenza

Licenza MIT. Vedere [LICENSE](../LICENSE).
