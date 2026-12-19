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
rsync -a --exclude '*.tmpl.html' --exclude board.json --exclude __pycache__ web/ "$R:$D/www/"
sed "s|@DIR@|$D|g" ops/now-board.service.in | ssh "$R" "cat > .config/systemd/user/now-board.service"
rsync -a ops/now-board.timer "$R:.config/systemd/user/"
ssh "$R" 'systemctl --user daemon-reload && systemctl --user enable --now now-board.timer && systemctl --user start now-board.service'
ssh "$R" "stat -c 'board.json %s bytes' $D/www/board.json"
# Since 2026-12-19 (plan step 5) the Worker serves the pages of now.htunteza.com; oslo serves only the data files.
# The rsync of web/ above stays until step 6 (the rollback path, and board.json lives in www/).
(cd cf && npm run --silent deploy)
