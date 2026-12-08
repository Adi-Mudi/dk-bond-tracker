#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/../.."
exec .venv/bin/python legacy/src/app.py --db legacy/data/bonds.db
