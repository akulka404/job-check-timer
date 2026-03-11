#!/bin/bash
# Rebuilds the Job Timer.app for the current directory location.
# Run this if you move the project to a different folder.
DIR="$(cd "$(dirname "$0")" && pwd)"

# Find Homebrew python3
PYTHON="/opt/homebrew/bin/python3.13"
if [ ! -f "$PYTHON" ]; then
    PYTHON="$(which python3)"
fi

rm -rf "$DIR/Job Timer.app"

osacompile -o "$DIR/Job Timer.app" \
  -e "do shell script \"$PYTHON $DIR/launch_timer.py &> /dev/null &
exit 0\""

xattr -cr "$DIR/Job Timer.app"
codesign --force --deep --sign - "$DIR/Job Timer.app" 2>/dev/null

echo "✅ Job Timer.app rebuilt for: $DIR"
echo "   Drag it to your Dock to launch with one click."
