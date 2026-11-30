#!/bin/bash
# Linux: ./instalar.sh ["/pasta/do/jogo"]  (sem argumento: usa a pasta acima desta, se tiver o .pck)
cd "$(dirname "$0")"
JOGO="${1:-}"
if [ -z "$JOGO" ] && ls ../*.pck >/dev/null 2>&1; then JOGO="$(cd .. && pwd)"; fi
if [ -z "$JOGO" ]; then read -r -p "Arraste aqui a pasta do jogo ORIGINAL e aperte Enter: " JOGO; JOGO="${JOGO//\'/}"; fi
PY=python3
if ! $PY -c 'import compression.zstd' 2>/dev/null && ! $PY -c 'import zstandard' 2>/dev/null; then
  echo "Seu Python não tem zstd. Instale o Python 3.14+ ou rode:  python3 -m pip install --user zstandard"; exit 1
fi
$PY aplicar.py "$JOGO"
