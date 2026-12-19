#!/usr/bin/env bash
# Deploy now_board to the remote host. Safe to run again. Run from any folder.
# Reads NOW_BOARD_REMOTE and NOW_BOARD_DIR from .env (copy .env.example to start).
set -euo pipefail
cd "$(dirname "$0")/.."
[ -f .env ] || { echo "deploy.sh: no .env; copy .env.example to .env and fill it" >&2; exit 1; }
set -a; . ./.env; set +a
R="${NOW_BOARD_REMOTE:?set NOW_BOARD_REMOTE in .env}"
D="${NOW_BOARD_DIR:?set NOW_BOARD_DIR in .env}"
ssh "$R" "mkdir -p $D/www $D/state .config/systemd/user"
rsync -a --delete --exclude __pycache__ board.py network.json board "$R:$D/"
rsync -a --chmod=F600 .env "$R:$D/.env"
sed "s|@DIR@|$D|g" ops/now-board.service.in | ssh "$R" "cat > .config/systemd/user/now-board.service"
rsync -a ops/now-board.timer "$R:.config/systemd/user/"
ssh "$R" 'systemctl --user daemon-reload && systemctl --user enable --now now-board.timer && systemctl --user start now-board.service'
ssh "$R" "stat -c 'board.json %s bytes' $D/www/board.json"
# The Worker now-edge serves the pages of now.htunteza.com (plan steps 5 and 6, 2026-12-20). oslo keeps only
# www/board.json (written by board.py); the Caddy there serves the data files to the Worker.
(cd cf && npm run --silent deploy)
