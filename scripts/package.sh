#!/usr/bin/env bash
# Builds what Decky installs: download/RemappyButtons.zip.
set -euo pipefail
cd "$(dirname "$0")/.."
pnpm run build
name="Remappy Buttons"
rm -rf out && mkdir -p "out/$name/dist" "out/$name/py_modules/remappy" download
cp main.py package.json plugin.json LICENSE README.md "out/$name/"
cp dist/index.js "out/$name/dist/"
cp py_modules/remappy/*.py "out/$name/py_modules/remappy/"
(cd out && python3 -m zipfile -c RemappyButtons.zip "$name")
cp out/RemappyButtons.zip download/
echo "download/RemappyButtons.zip"
