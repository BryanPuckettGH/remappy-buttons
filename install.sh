#!/usr/bin/env bash
# Installs or updates Remappy Buttons (Desktop Mode, Konsole).
#   bash install.sh                      downloads the latest zip
#   bash install.sh RemappyButtons.zip   uses a zip you already have
set -euo pipefail
# The file of the latest release, because GitHub counts those downloads. The same zip is on main, in case that one is not there.
URL="https://github.com/BryanPuckettGH/remappy-buttons/releases/latest/download/RemappyButtons.zip"
SPARE="https://github.com/BryanPuckettGH/remappy-buttons/raw/main/download/RemappyButtons.zip"
PLUGINS="$HOME/homebrew/plugins"
[ "$EUID" -ne 0 ] || { echo "Run this without sudo. It asks for your password itself."; exit 1; }
[ -d "$PLUGINS" ] || { echo "Decky Loader is not installed: $PLUGINS is missing."; exit 1; }
TMP="$(mktemp -d)"
trap 'rm -rf "$TMP"' EXIT
if [ $# -gt 0 ]; then cp "$1" "$TMP/p.zip"; else curl -fL "$URL" -o "$TMP/p.zip" || curl -fL "$SPARE" -o "$TMP/p.zip"; fi
python3 -m zipfile -e "$TMP/p.zip" "$TMP/x"
[ -f "$TMP/x/Remappy Buttons/main.py" ] || { echo "That zip is not Remappy Buttons."; exit 1; }
sudo -v
# Stop first, so a running copy gives the buttons back before it is replaced.
sudo systemctl stop plugin_loader.service
trap 'sudo systemctl start plugin_loader.service; rm -rf "$TMP"' EXIT
sudo rm -rf "$PLUGINS/Remappy Buttons"
sudo cp -r "$TMP/x/Remappy Buttons" "$PLUGINS/"
sudo chown -R root:root "$PLUGINS/Remappy Buttons"
echo "Installed. Go back to Game Mode, press the ... button and open Decky."
