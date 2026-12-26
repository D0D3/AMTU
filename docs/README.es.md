# AMTU (Apple Music Tag Updater)

[Version en français](../README.md) | [English version](README.en.md) | [Versione italiana](README.it.md) | [Versión española](README.es.md) | [Versão em português](README.pt.md) | [Deutsch Version](README.de.md)

AMTU es una herramienta gráfica en Python que actualiza las etiquetas de archivos MP3 a partir de varias fuentes musicales (MusicBrainz, Discogs, iTunes) para organizar mejor su biblioteca de Apple Music.

⚠️ **Importante**: esta herramienta es solo para archivos MP3 que posea legalmente (comprados o descargados). No funciona con temas en streaming o de suscripción. Escribe directamente en sus archivos: pruebe primero con una copia.

## 🌟 Funciones principales

- Sello (campo Compositor), número de catálogo (Agrupación), género y artista del álbum
- Quita el sufijo «- Single» de los nombres de álbum
- Opción para conservar los campos ya rellenados; sus reglas de géneros siguen teniendo prioridad
- Búsqueda en MusicBrainz, Discogs e iTunes, agrupada por álbum/EP
- Enlaces de búsqueda en Beatport y Spotify para comprobar o completar a mano
- Vistas con barra lateral y de tabla, tema claro u oscuro, arrastrar y soltar
- Registros y exportación CSV

## 🌍 Idiomas

Francés, inglés, italiano, español, portugués y alemán. Elíjalo arriba en la ventana (FR, ES…): la interfaz y la guía integrada cambian al momento y la elección se recuerda.

## 🔧 Requisitos

- Python 3.12 (versión probada), en macOS
- Las siguientes bibliotecas de Python:
  - pywebview
  - mutagen
  - python3-discogs-client
  - musicbrainzngs
  - requests

## 📦 Instalación y configuración de las API

1. Clone el repositorio:
```bash
git clone https://github.com/D0D3/AMTU.git
cd AMTU
```

2. Instale las dependencias:
```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

3. API:

- **MusicBrainz**: sin configuración (activado por defecto)
- **iTunes Search**: gratuito, sin clave; el sello sale de la mención ℗ y se usa si MusicBrainz y Discogs no encuentran nada. Su género nunca se usa.
- **Discogs** [(crear un token)](https://www.discogs.com/settings/developers): cree una cuenta, abra los ajustes de desarrollador y genere un token personal.
- **Beatport** y **Spotify**: no se usan sus API; solo se ofrecen enlaces de búsqueda.

4. Introduzca sus claves en la aplicación con **Ajustes API** (incluye prueba de conexión). Se guardan en `config/settings.json`, legible solo por usted. Los antiguos `api_keys.json` y `set_api_config.json` se importan en el primer inicio.

## 🚀 Uso

El botón **?** abre una guía de uso en el idioma elegido.

1. Inicie el programa:
```bash
python main.py
```

2. En la ventana:

   - Haga clic en un servicio para activarlo o desactivarlo (verde = activo, naranja = problema, rojo = desactivado); ↻ reconecta. Para Discogs, introduzca el token y active el servicio
   - Pulse **Explorar** o suelte una carpeta
   - Deje marcada «No modificar los campos ya rellenados» para completar solo los vacíos
   - Pulse **Iniciar procesamiento** (abajo a la derecha); «Mostrar registro» abre el registro
   - Los dos iconos cambian entre barra lateral y tabla; ☾ / ☀ cambia el tema
   - Haga clic en el título de una columna para ordenar. Haga doble clic en una celda para modificarla y luego en «Guardar cambios»: el valor se escribe en todos los archivos del álbum.

Las búsquedas se guardan en `config/cache.json` (90 días, 3 días para los «no encontrados»). Borre el archivo para buscar todo de nuevo.

### Icono en macOS
```bash
./tools/installer_app.sh
```
Crea `AMTU.app` en `~/Applications`: ábrala desde Spotlight o Launchpad y arrástrela al Dock. Sigue vinculada a la carpeta del proyecto; vuelva a ejecutar el script si la mueve.

## 📝 Registros e informes

- `error_log.csv`: errores
- `not_found_log.csv`: archivos no encontrados
- **Exportar registros** escribe un registro con fecha y hora en la carpeta `logs/`

## ⚙️ Reglas de géneros

Pulse **Editar Géneros**, elija la pestaña Géneros, Sellos o Artistas, añada, modifique o elimine reglas y guarde. Estas reglas tienen prioridad sobre cualquier otro género.

## 📁 Archivos de configuración

- `config/settings.json`: ajustes y claves API
- `config/cache.json`: caché de búsquedas
- `i18n/`: traducciones
- `config/genre_mappings.json`: reglas de géneros
  ```json
  {
    "genres": { "dnb": "Drum & Bass", "jungle": "Drum & Bass" },
    "labels": { "hospital records": "Drum & Bass" },
    "artists": { "netsky": "Drum & Bass" }
  }
  ```

## 🔨 Para desarrolladores

`main.py` (entrada), `src/web/` (interfaz), `src/services/` (MusicBrainz, Discogs, iTunes), `src/processor.py` (análisis y búsqueda), `src/tagging.py` (ID3), `src/matching.py`, `src/cache.py`, `src/settings.py`, `src/genre_manager.py`, `src/models.py`. Pruebas:

```bash
pip install -r requirements-dev.txt
python -m pytest
```

## 🤝 Contribuir

Las contribuciones son bienvenidas: haga un fork, cree una rama, haga commit, push y abra una pull request.

## 📄 Licencia

Licencia MIT. Vea [LICENSE](../LICENSE).
