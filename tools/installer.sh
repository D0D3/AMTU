#!/bin/sh
# Installe ou met à jour AMTU : le programme est copié dans le profil, les bibliothèques
# sont installées à part et AMTU.app est créée. Les données personnelles (dossier config)
# ne sont jamais remplacées.
set -e
source_dir="$(cd "$(dirname "$0")/.." && pwd)"
home="${AMTU_HOME:-$HOME/Library/Application Support/AMTU}"

python=""
for candidate in python3.13 python3.12 python3.11 python3.10 python3; do
    for found in "$(command -v $candidate 2>/dev/null || true)" \
            "/opt/homebrew/bin/$candidate" "/usr/local/bin/$candidate"; do
        if [ -x "$found" ] && "$found" -c 'import sys; sys.exit(sys.version_info < (3, 10))' 2>/dev/null; then
            python="$found"
            break 2
        fi
    done
done
if [ -z "$python" ]; then
    echo "Python 3.10 ou plus récent est nécessaire : https://www.python.org/downloads/"
    exit 1
fi

echo "1/3 Copie du programme dans $home"
mkdir -p "$home"
rm -rf "$home/app.new"
mkdir "$home/app.new"
(cd "$source_dir" && cp -R main.py requirements.txt src i18n assets tools "$home/app.new/")
find "$home/app.new" -name __pycache__ -type d -prune -exec rm -rf {} +

echo "2/3 Installation des bibliothèques (quelques minutes la première fois)"
[ -x "$home/venv/bin/python" ] || "$python" -m venv "$home/venv"
"$home/venv/bin/python" -m pip install -q --disable-pip-version-check \
    -r "$home/app.new/requirements.txt" py2app

# le programme n'est remplacé qu'une fois les bibliothèques installées
rm -rf "$home/app"
mv "$home/app.new" "$home/app"
ln -s ../venv "$home/app/.venv"
# première installation depuis un dossier qui contient déjà des réglages : on les reprend
"$home/venv/bin/python" -c 'import sys; sys.path.insert(0, sys.argv[1]); from userdata import prepare; prepare(sys.argv[2], sys.argv[3])' \
    "$home/app/src" "$home/config" "$source_dir/config"

echo "3/3 Création de l'application"
sh "$home/app/tools/installer_app.sh"
echo "Terminé. Vos réglages sont dans $home/config"
