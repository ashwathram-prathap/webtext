#!/bin/sh
# Puts the pinned libraries in ./venv next to the tool.
set -e
cd "$(dirname "$0")"
python3 -m venv venv
venv/bin/pip install --quiet -r requirements.txt
echo "Ready. Try: ./webtext https://en.wikipedia.org/wiki/Moss"
