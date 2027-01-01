#!/bin/sh
# Puts the pinned libraries in ./venv next to the tool.
set -e
cd "$(dirname "$0")"
found="$(python3 -c 'import sys; print("%d.%d" % sys.version_info[:2])')" || { echo "Python 3.11 or newer is needed, and no working python3 was found." >&2; exit 1; }
case "$found" in
  3.[0-9]|3.10|[012].*) echo "Python 3.11 or newer is needed (the pinned libraries do not install on older ones). python3 here is $found." >&2; exit 1 ;;
esac
python3 -m venv venv
venv/bin/pip install --quiet -r requirements.txt
echo "Ready. Try: ./webtext https://en.wikipedia.org/wiki/Moss"
