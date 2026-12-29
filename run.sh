#!/usr/bin/env bash
# ReceiptHub 一键准备 + 可选 verifier。
# 用法：bash run.sh [branch] [node-bin]
set -euo pipefail

ROOT="$(cd "$(dirname "$0")" && pwd)"
PY="${PYTHON:-python}"
BRANCH="${1:-solution-ref}"
NODE_BIN="${2:-${NODE_BIN:-node}}"

export DATABASE_URL="${DATABASE_URL:-postgresql+asyncpg://postgres:clawhunt123@127.0.0.1:5433/receipt_hub}"
export MEDIA_ROOT="${MEDIA_ROOT:-$ROOT/api/media}"

echo "[1/3] alembic upgrade head"
(cd "$ROOT/api" && "$PY" -m alembic upgrade head)
echo "[2/3] python -m app.seed"
(cd "$ROOT/api" && PYTHONPATH="$ROOT/api" "$PY" -m app.seed)
echo "[3/3] verifier on branch $BRANCH"
"$PY" "$ROOT/verifier/run_verifier.py" --branch "$BRANCH" --node-bin "$NODE_BIN"
