#!/bin/sh
# usage: shot.sh A 2100 3600  (name, desktop height, phone height)
cd "$(dirname "$0")"
chromium --headless --no-sandbox --disable-gpu --hide-scrollbars --force-device-scale-factor=1 --window-size=1440,$2 --screenshot=$PWD/$1-desktop.png file://$PWD/$1.html 2>/dev/null
chromium --headless --no-sandbox --disable-gpu --hide-scrollbars --force-device-scale-factor=2 --window-size=390,$3 --screenshot=$PWD/$1-phone.png file://$PWD/$1.html 2>/dev/null
