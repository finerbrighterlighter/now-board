#!/bin/sh
# Build web/fonts/ from the variable Atkinson Hyperlegible sources (needs fonttools + brotli).
# The weight axis keeps 400 to 800. Kerning is dropped to meet the 35000 byte font budget.
set -eu
ENV="$(dirname "$0")/../.env"
[ -f "$ENV" ] && { set -a; . "$ENV"; set +a; }
SRC="${1:-${NOW_BOARD_FONTS_SRC:?pass a font folder or set NOW_BOARD_FONTS_SRC in .env}}"
SRC="$(eval echo "$SRC")"
PY="${PYTHON:-python3}"
OUT="$(dirname "$0")/../web/fonts"
TMP="$(mktemp -d)"
U="U+0020-007E,U+00A0-00FF,U+2013,U+00B7,U+2026,U+00B0,U+2192,U+2190,U+2191,U+2193"
mkdir -p "$OUT"
for pair in Next:ahn Mono:ahm; do
  n="${pair%%:*}"; o="${pair##*:}"
  "$PY" -m fontTools.varLib.instancer "$SRC/AtkinsonHyperlegible$n.woff2" wght=400:800 -o "$TMP/$n.ttf"
  "$PY" -m fontTools.subset "$TMP/$n.ttf" --unicodes="$U" --flavor=woff2 --layout-features='' \
    --no-hinting --desubroutinize --name-IDs='' --output-file="$OUT/$o.woff2"
done
rm -r "$TMP"
ls -l "$OUT"
