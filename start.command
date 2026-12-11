#!/bin/bash
# NIT-CAD starten – macOS: im Finder doppelklicken.
# Falls macOS das verweigert: einmal im Terminal   chmod +x start.command start.sh
cd "$(dirname "$0")" || exit 1
exec bash ./start.sh "$@"
