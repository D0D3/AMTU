# AMTU (Apple Music Tag Updater)

[Version en français](README.md) | [English version](docs/README.en.md) | [Versione italiana](docs/README.it.md) | [Versión española](docs/README.es.md) | [Versão em português](docs/README.pt.md) | [Deutsch Version](docs/README.de.md)

AMTU est un outil graphique Python permettant de mettre à jour automatiquement les tags des fichiers MP3 en utilisant plusieurs sources de données musicales (MusicBrainz, Discogs, iTunes) pour une meilleure organisation de votre bibliothèque Apple Music.

⚠️ **Important**: Cet outil est conçu uniquement pour les fichiers MP3 que vous possédez légalement (achetés ou téléchargés) destinés à l'organisation via la bibliothèque Apple Music. Il n'est pas compatible avec les morceaux streamés ou faisant partie d'un service d'abonnement Apple Music ou autres. AMTU est destiné à l'organisation et à la gestion de votre bibliothèque musicale personnelle dans Apple Music, en améliorant spécifiquement les métadonnées pour une meilleure expérience avec l'application.

## 🌟 Fonctionnalités Principales

- **Optimisation pour Apple Music** :
  - Mise à jour de l'artiste d'album pour un meilleur regroupement des albums dans Apple Music
  - Nettoyage automatique des noms d'albums (suppression du suffixe "- Single")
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

- Python 3.12 (version testée), sous macOS
- Les bibliothèques Python suivantes :
  - pywebview
  - mutagen
  - discogs-client
  - musicbrainzngs
  - requests

## 📦 Installation et Configuration des APIs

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

- **MusicBrainz** : Pas de configuration nécessaire (activé par défaut)

- **iTunes Search** : gratuit, sans clé ; label tiré de la mention ℗, utilisé si MusicBrainz et Discogs échouent. Son genre n'est jamais repris.
- **Beatport** et **Spotify** : aucun accès à leur API ; des liens de recherche (album sur Beatport, morceau sur Spotify) sont proposés pour ce qui n'est pas trouvé.
- **Genres** : vos règles (`genre_mappings.json`) priment, même sur un genre déjà rempli.

- **Discogs API** [(Créer un token)](https://www.discogs.com/settings/developers) :
  - Créez un compte Discogs
  - Allez dans les paramètres développeur
  - Générez un nouveau token personnel

4. Saisissez vos clés dans l'application, bouton **Réglages API** (test de connexion inclus). Elles sont enregistrées dans `config/settings.json` (lisible par vous seul). Les anciens fichiers `api_keys.json` et `set_api_config.json` sont repris au premier lancement.

## 🚀 Utilisation

Le bouton **?** de l'application ouvre un guide d'utilisation dans la langue choisie.

1. Lancez le programme :
```bash
python main.py
```

2. Dans l'interface graphique :
   - Choisissez l'affichage en haut : **Barre latérale** ou **Tableau** (résultats par album, liens Beatport et Spotify) ; « ↻ » reconnecte les services ; ☾ / ☀ bascule entre sombre et clair ; la langue se choisit en haut (FR, EN, DE…)
   - Cliquez sur un titre de colonne pour trier. Double-cliquez sur une cellule pour la modifier, puis sur « Enregistrer » : la valeur est écrite dans tous les fichiers de l’album.
   - Cliquez sur le voyant d'un service pour l'activer ou le désactiver : vert = actif, orange = problème, rouge = désactivé. Les services activés sont connectés automatiquement au démarrage
   - Saisissez vos clés dans **Réglages API**
   - [Optionnel] Configurez vos règles de mapping de genres
   - Option « Ne pas modifier les champs déjà remplis » (cochée par défaut) ; « - Single » est toujours retiré du nom d'album
   - Sélectionnez un dossier (ou utilisez le drag & drop)
   - Lancez le traitement ; le journal est replié, « Afficher le journal » l'ouvre

Les recherches sont mises en cache dans `config/cache.json` (90 jours, 3 jours pour les « non trouvés »). Supprimez ce fichier pour tout rechercher à nouveau.

### Icône sur macOS
```bash
./tools/installer_app.sh
```
Crée `AMTU.app` dans `~/Applications` : ouvrez-la depuis Spotlight ou le Launchpad, et glissez-la dans le Dock. Elle reste reliée au dossier du projet ; relancez le script si vous le déplacez.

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

## 📁 Fichiers de Configuration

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

## 🤝 Contribution

Les contributions sont les bienvenues ! N'hésitez pas à :
1. Fork le projet
2. Créer une branche pour votre fonctionnalité
3. Commiter vos changements
4. Pousser sur votre fork
5. Ouvrir une Pull Request

## 📄 Licence

Ce projet est sous licence MIT. Voir le fichier [LICENSE](LICENSE) pour plus de détails.