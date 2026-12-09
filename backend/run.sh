#!/usr/bin/env bash
# Set up local search when needed, then start the API on http://127.0.0.1:8000.
set -eo pipefail
here="$(cd "$(dirname "$0")" && pwd)"
cd "$here/.."
python="$here/supplementsrx_env/bin/python"

if [ ! -f .env ]; then
  (umask 077; cp -n .env.example .env)
  echo "Created .env from .env.example. Add your Aura and ASU settings, then restart to use them."
fi

if [ ! -x "$python" ] ||
   ! compgen -G "$here/data/embeddings/medcpt-bm25-v1-*/manifest.json" >/dev/null ||
   ! compgen -G "$here/data/retrieval/indexing-inputs-v1-*/corpus_manifest.json" >/dev/null ||
   ! "$python" -c '
from importlib.util import find_spec

modules = ("certifi", "dotenv", "faiss", "fastapi", "httpx", "neo4j", "numpy",
           "tokenizers", "torch", "transformers", "uvicorn")
raise SystemExit(not all(find_spec(name) is not None for name in modules))
'; then
  "$here/setup.sh"
fi

port="${PORT:-8000}"
exec "$python" -m uvicorn backend.app:app --host 127.0.0.1 --port "$port"
