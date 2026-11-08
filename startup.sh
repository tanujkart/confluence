#!/bin/bash
# Azure App Service (Linux, Python) startup command. App Service routes to the port in WEBSITES_PORT (8000).
# CORS/XSRF are off because App Service terminates TLS and proxies the websocket; access control is Entra ID sign-in (see docs/AZURE.md).
HERE="$(cd "$(dirname "$0")" && pwd)"      # run from wherever the platform unpacked us
cd "$HERE"
# Dependencies are pre-installed in the package (see infra/package.sh); no server-side build needed.
export PYTHONPATH="$HERE/.python_packages/lib/site-packages:${PYTHONPATH:-}"
export GRANTSCOUT_DATA="${GRANTSCOUT_DATA:-$HERE/data}"
export GRANTSCOUT_DB="${GRANTSCOUT_DB:-/home/grantscout/app.sqlite}"   # /home persists across restarts on App Service Linux
mkdir -p "$(dirname "$GRANTSCOUT_DB")"
exec python -m streamlit run app.py --server.port="${PORT:-8000}" --server.address=0.0.0.0 \
  --server.headless=true --server.enableCORS=false --server.enableXsrfProtection=false
