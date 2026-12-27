#!/bin/sh
# Crée AMTU.app dans /Applications, ou ~/Applications sans les droits (macOS). L'application reste reliée à ce dossier :
# les mises à jour du code sont prises en compte sans la recréer. Relancer ce script
# seulement si le dossier est déplacé ou si l'icône change.
set -e
cd "$(dirname "$0")/.."
PYTHON="$PWD/.venv/bin/python"
[ -x "$PYTHON" ] || { echo "Environnement absent : python3 -m venv .venv puis .venv/bin/pip install -r requirements.txt"; exit 1; }
"$PYTHON" -c 'import py2app' 2>/dev/null || "$PYTHON" -m pip install -q py2app

work="$(mktemp -d)"
trap 'rm -rf "$work"' EXIT
mkdir "$work/AMTU.iconset"
for size in 16 32 128 256 512; do
    sips -z $size $size assets/icon.png --out "$work/AMTU.iconset/icon_${size}x${size}.png" >/dev/null
    sips -z $((size * 2)) $((size * 2)) assets/icon.png --out "$work/AMTU.iconset/icon_${size}x${size}@2x.png" >/dev/null
done
iconutil -c icns "$work/AMTU.iconset" -o "$work/AMTU.icns"

AMTU_ICNS="$work/AMTU.icns" "$PYTHON" tools/setup_app.py -q py2app --alias \
    --dist-dir "$work/dist" --bdist-base "$work/build" >/dev/null

# en mode « alias », l'icône n'est qu'un lien vers le dossier temporaire : on la copie
resources="$work/dist/AMTU.app/Contents/Resources"
rm -f "$resources/AMTU.icns"
cp "$work/AMTU.icns" "$resources/AMTU.icns"
codesign --force --sign - "$work/dist/AMTU.app" 2>/dev/null

target="${AMTU_APPS_DIR:-/Applications}"
[ -z "$AMTU_APPS_DIR" ] && [ ! -w "$target" ] && target="$HOME/Applications"
mkdir -p "$target"
# ancienne installation dans le dossier personnel : on évite d'avoir deux icônes
old="$HOME/Applications/AMTU.app"
if [ "$target" = "/Applications" ] && grep -qs "io.github.d0d3.amtu" "$old/Contents/Info.plist"; then
    rm -rf "$old"
fi
rm -rf "$target/AMTU.app"
mv "$work/dist/AMTU.app" "$target/"
echo "Installée : $target/AMTU.app"
