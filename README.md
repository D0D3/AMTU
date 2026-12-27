# AMTU (Apple Music Tag Updater)

[Version en français](README.md) | [English version](docs/README.en.md) | [Versione italiana](docs/README.it.md) | [Versión española](docs/README.es.md) | [Versão em português](docs/README.pt.md) | [Deutsch Version](docs/README.de.md)

AMTU est un outil graphique Python permettant de mettre à jour automatiquement les tags des fichiers MP3 en utilisant plusieurs sources de données musicales (MusicBrainz, Discogs, iTunes) pour une meilleure organisation de votre bibliothèque Apple Music.

⚠️ **Important**: Cet outil est conçu uniquement pour les fichiers MP3 que vous possédez légalement (achetés ou téléchargés) destinés à l'organisation via la bibliothèque Apple Music. Il n'est pas compatible avec les morceaux streamés ou faisant partie d'un service d'abonnement Apple Music ou autres. AMTU est destiné à l'organisation et à la gestion de votre bibliothèque musicale personnelle dans Apple Music, en améliorant spécifiquement les métadonnées pour une meilleure expérience avec l'application.

## 🌟 Fonctionnalités Principales

- **Optimisation pour Apple Music** :
  - Mise à jour de l'artiste d'album pour un meilleur regroupement des albums dans Apple Music
  - Suffixe « - Single » retiré seulement quand le numéro de catalogue est connu (sinon il sert de repère)
  - Numéro de catalogue écrit uniquement s'il vient de la même sortie (single, EP ou album)
  - Organisation intelligente de la bibliothèque pour une meilleure expérience visuelle

- **Enrichissement des métadonnées** :
  - Label (stocké dans le champ Composer)
  - Numéro de catalogue (stocké dans le champ Grouping)
  - Artiste de l'album (stocké dans le champ Band)

- Interface graphique conviviale avec support du drag & drop
- Recherche multi-sources (MusicBrainz, Discogs, iTunes)
- Mise à jour automatique des tags
- Préservation des métadonnées existantes
- Gestion des erreurs et logs détaillés
- Export des résultats et des logs
- Support du traitement par lots
- Regroupement intelligent par album/EP

## 🌍 Support Multilingue

AMTU est disponible dans les langues suivantes :
- 🇫🇷 Français
- 🇬🇧 Anglais
- 🇮🇹 Italien
- 🇪🇸 Espagnol
- 🇵🇹 Portugais
- 🇩🇪 Deutsch

Caractéristiques du support multilingue :
- Interface utilisateur entièrement traduite
- Changement de langue dynamique sans redémarrage
- Conservation des préférences linguistiques
- Messages d'erreur et logs localisés
- Documentation disponible dans toutes les langues supportées

Pour changer la langue :
1. Lancez AMTU
2. En haut de la fenêtre, ouvrez le sélecteur de langue (FR, EN…)
3. Choisissez votre langue préférée
4. L'interface se met à jour automatiquement

## 🔧 Prérequis

> **Windows et Linux :** pas encore pris en charge. L’installateur est réservé à macOS et l’application n’a été testée que sur macOS.

- Python 3.10 ou plus récent (testé avec 3.12), sous macOS
- Les bibliothèques Python suivantes :
  - pywebview
  - mutagen
  - discogs-client
  - musicbrainzngs
  - requests

## 📦 Installation et Configuration des APIs

### Installer ou mettre à jour (macOS)

1. Installez Python 3.10 ou plus récent ([python.org](https://www.python.org/downloads/), testé avec 3.12).
2. Depuis la [dernière release](https://github.com/D0D3/AMTU/releases/latest), téléchargez `AMTU-vX.Y.Z.zip` et `AMTU-vX.Y.Z.zip.sha256` dans le même dossier.
3. Vérifiez le fichier dans le Terminal (la réponse doit se terminer par `OK`) :
   ```bash
   cd ~/Downloads
   shasum -a 256 -c AMTU-vX.Y.Z.zip.sha256
   ```
   L’empreinte détecte un fichier abîmé ou modifié en route. Pour vérifier en plus qu’il a bien été fabriqué par ce dépôt ([GitHub CLI](https://cli.github.com)) :
   ```bash
   gh attestation verify AMTU-vX.Y.Z.zip --repo D0D3/AMTU
   ```
4. Décompressez, puis double-cliquez sur **Installer AMTU.command**. La première fois, macOS peut le bloquer : **Réglages Système → Confidentialité et sécurité → Ouvrir quand même**. Les bibliothèques sont téléchargées et `AMTU.app` est créée dans `/Applications`.

**Mise à jour :** mêmes étapes avec la nouvelle release. Le programme est remplacé ; vos réglages, clés, règles de genre et cache sont conservés.

**Vos données** sont dans `~/Library/Application Support/AMTU/config` (dans le Finder : ⌘⇧G). Si vous utilisiez AMTU depuis un dossier cloné, lancez-le une fois : ses fichiers `config/` y sont copiés, sans remplacer ce qui existe.

**Désinstaller :** supprimez `/Applications/AMTU.app` et `~/Library/Application Support/AMTU` (vos données comprises).

### Depuis les sources (développement)

1. Clonez le repository :
```bash
git clone https://github.com/D0D3/AMTU.git
cd AMTU
```

2. Installez les dépendances :
```bash
pip install -r requirements.txt
```

3. Configuration des APIs :

- **MusicBrainz** : sans clé (activé par défaut). Indiquez dans **Réglages API** un contact (e-mail ou site) : MusicBrainz le demande pour identifier les utilisateurs

- **iTunes Search** : gratuit, sans clé ; label tiré de la mention ℗, utilisé si MusicBrainz et Discogs échouent. Son genre n'est jamais repris.
- **Beatport** et **Spotify** : aucun accès à leur API ; des liens de recherche (album sur Beatport, morceau sur Spotify) sont proposés pour ce qui n'est pas trouvé.
- **Genres** : vos règles (`genre_mappings.json`) priment, même sur un genre déjà rempli.

- **Discogs API** [(Créer un token)](https://www.discogs.com/settings/developers) :
  - Créez un compte Discogs
  - Allez dans les paramètres développeur
  - Générez un nouveau token personnel

4. Saisissez vos clés dans l'application, bouton **Réglages API** (test de connexion inclus). Elles sont enregistrées dans `~/Library/Application Support/AMTU/config/settings.json` (lisible par vous seul). Les anciens fichiers `api_keys.json` et `set_api_config.json` sont repris au premier lancement.

## 🚀 Utilisation

Le bouton **?** de l'application ouvre un guide d'utilisation dans la langue choisie.

1. Lancez le programme :
```bash
python main.py
```

2. Dans l'interface graphique :
   - Choisissez l'affichage en haut : **Barre latérale** ou **Tableau** (une ligne par titre, avec les liens vers les sources) ; « ↻ » reconnecte les services ; ☾ / ☀ bascule entre sombre et clair ; la langue se choisit en haut (FR, EN, DE…)
   - Le tableau liste chaque titre dès le choix du dossier. Après le traitement : ✓ si le numéro de catalogue est connu, ✗ sinon (liens de la colonne Alternative pour le chercher). Cliquez sur un titre de colonne pour trier. Double-cliquez sur une cellule pour la modifier, puis sur « Enregistrer » : seul ce fichier est modifié. La colonne Source ouvre la fiche utilisée ; survolez l’icône pour voir les données reprises.
   - Cliquez sur le voyant d'un service pour l'activer ou le désactiver : vert = actif, orange = problème, rouge = désactivé. Les services activés sont connectés automatiquement au démarrage
   - Saisissez vos clés dans **Réglages API**
   - [Optionnel] Configurez vos règles de mapping de genres
   - Option « Ne pas modifier les champs déjà remplis » (cochée par défaut) ; « - Single » reste tant que le numéro de catalogue n'est pas trouvé
   - Sélectionnez un dossier (ou utilisez le drag & drop)
   - Lancez le traitement ; le journal est replié, « Afficher le journal » l'ouvre

Les recherches sont mises en cache dans `~/Library/Application Support/AMTU/config/cache.json` (90 jours, 3 jours pour les « non trouvés »). Supprimez ce fichier pour tout rechercher à nouveau.

### Icône sur macOS
```bash
./tools/installer_app.sh
```
Crée `AMTU.app` dans `/Applications` : ouvrez-la depuis Spotlight ou le Launchpad, et glissez-la dans le Dock. Elle reste reliée au dossier du projet ; relancez le script si vous le déplacez.

## 📝 Logs et Rapports

AMTU génère plusieurs fichiers de logs :
- `error_log.csv` : Liste des erreurs rencontrées
- `not_found_log.csv` : Liste des fichiers non trouvés
- Logs de traitement exportables avec horodatage

## ⚙️ Configuration

### Services API
Les services peuvent être activés/désactivés individuellement :
- MusicBrainz (activé par défaut)
- iTunes (sans clé)
- Discogs (nécessite un token)

### Configuration des Genres
L'éditeur de mapping des genres permet de :
1. Définir des règles de mapping de genres via l'interface graphique
2. Gérer trois types de règles :
   - Mappings de genres (conversion d'un genre vers un autre)
   - Règles basées sur les labels (attribution d'un genre selon le label)
   - Règles basées sur les artistes (attribution d'un genre selon l'artiste)
3. Les configurations sont sauvegardées dans `genre_mappings.json`

Pour accéder à l'éditeur :
1. Lancez AMTU
2. Cliquez sur « Éditer les Genres »
3. Choisissez l'onglet Genres, Labels ou Artistes
4. Ajoutez, modifiez directement ou supprimez des règles
5. Cliquez sur « Sauvegarder »

**Import / export** : « Exporter JSON » ou « Exporter XML » écrit les règles des trois onglets dans un fichier. « Importer… » relit l'un ou l'autre format et ajoute ces règles aux vôtres (à source identique, le fichier l'emporte), sans en supprimer ; rien n'est enregistré avant « Sauvegarder ». Les règles intégrées au programme ne sont pas exportées.

```xml
<mappings>
  <genres><rule source="dnb" genre="Drum &amp; Bass" /></genres>
  <labels><rule source="critical music" genre="Drum &amp; Bass" /></labels>
  <artists />
</mappings>
```

## 📁 Fichiers de Configuration

`~/Library/Application Support/AMTU/config/` :

- `settings.json` : réglages et clés API
- `cache.json` : cache des recherches
- `genre_mappings.json` : Configuration des règles de mapping de genres
  ```json
  {
    "genres": {
      "dnb": "Drum & Bass",
      "jungle": "Drum & Bass"
    },
    "labels": {
      "hospital records": "Drum & Bass",
      "ram records": "Drum & Bass"
    },
    "artists": {
      "netsky": "Drum & Bass",
      "high contrast": "Drum & Bass"
    }
  }
  ```
- `i18n/` : Dossier contenant les fichiers de traduction
  ```
  i18n/
  ├── en.json    # Anglais
  ├── fr.json    # Français
  ├── it.json    # Italien
  ├── es.json    # Espagnol
  ├── pt.json    # Portugais
  └── de.json    # Allemand
  ```

## 🔨 Pour les Développeurs

### Structure du Code
- **main.py** : point d'entrée
- **web/** : interface (fenêtre pywebview, page HTML/CSS/JS et son contrôleur)
- **services/** : MusicBrainz, Discogs, iTunes
- **processor.py** : scan, groupement par album, recherche parallèle
- **tagging.py** : lecture et écriture ID3
- **matching.py**, **cache.py**, **settings.py** : score, cache, réglages
- **genre_manager.py** : Gestion et détection des genres
- **models.py** : Modèles de données et structures
  ```python
  @dataclass
  class TrackMetadata:
      title: str               # Titre de la piste
      artist: str             # Artiste principal
      album: str              # Nom de l'album
      label: Optional[str]    # Label (stocké dans Composer)
      catalog_number: Optional[str]  # Numéro de catalogue
      artist_sort: Optional[str]     # Nom de tri de l'artiste
      is_single: bool = False        # Indicateur de single
      confidence: float = 0.0        # Score de confiance de la correspondance
      source: str = ""              # Source de la métadonnée (MusicBrainz, Discogs, iTunes)
      genre: Optional[str] = None   # Genre musical
  ```

### Tests
```bash
pip install -r requirements-dev.txt
python -m pytest
```

### Publier une version
Pousser une étiquette `v…` lance les tests puis publie la release (archive, empreinte SHA256, attestation de provenance) :
```bash
git tag v1.2.0 && git push origin v1.2.0
```

## 🤝 Contribution

Les contributions sont les bienvenues ! N'hésitez pas à :
1. Fork le projet
2. Créer une branche pour votre fonctionnalité
3. Commiter vos changements
4. Pousser sur votre fork
5. Ouvrir une Pull Request

## 📄 Licence

Ce projet est sous licence MIT. Voir le fichier [LICENSE](LICENSE) pour plus de détails.