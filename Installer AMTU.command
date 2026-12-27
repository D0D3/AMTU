#!/bin/sh
# Double-cliquez pour installer ou mettre à jour AMTU.
sh "$(dirname "$0")/tools/installer.sh"
echo
printf "Appuyez sur Entrée pour fermer."
read -r _
