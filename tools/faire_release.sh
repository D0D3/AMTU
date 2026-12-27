#!/bin/sh
# Fabrique dist/AMTU-<version>.zip et son empreinte SHA256.
# Seuls les fichiers suivis par git sont inclus : ni clés, ni mapping personnel.
set -e
cd "$(dirname "$0")/.."
version="$1"
ref="${2:-HEAD}"
[ -n "$version" ] || { echo "Usage : tools/faire_release.sh v1.2.0 [référence git]"; exit 1; }
mkdir -p dist
git archive --format=zip --prefix="AMTU-$version/" -o "dist/AMTU-$version.zip" "$ref"
(cd dist && shasum -a 256 "AMTU-$version.zip" > "AMTU-$version.zip.sha256")
echo "dist/AMTU-$version.zip"
cat "dist/AMTU-$version.zip.sha256"
