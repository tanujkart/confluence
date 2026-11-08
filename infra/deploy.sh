#!/bin/bash
# Deploy Confluence to Azure App Service (Linux). Prereqs: `az login`, and `az account set --subscription <id>`.
# Usage: SIMPLER_GRANTS_API_KEY=... ./infra/deploy.sh [resource-group] [app-name] [region]
set -euo pipefail
cd "$(dirname "$0")/.."
RG="${1:-rg-confluence}"
APP="${2:-confluence-$RANDOM}"        # must be globally unique: becomes https://$APP.azurewebsites.net
LOC="${3:-eastus}"
PLAN="plan-confluence"

./infra/package.sh

az group create -n "$RG" -l "$LOC" -o none
az appservice plan create -g "$RG" -n "$PLAN" --is-linux --sku B1 -o none
az webapp create -g "$RG" -p "$PLAN" -n "$APP" --runtime "PYTHON:3.12" -o none

# Streamlit needs websockets; one instance only (SQLite state lives on the persistent /home volume).
az webapp config set -g "$RG" -n "$APP" --web-sockets-enabled true --always-on true \
  --startup-file "bash startup.sh" --generic-configurations '{"healthCheckPath": "/_stcore/health"}' -o none
az webapp update -g "$RG" -n "$APP" --https-only true -o none

SETTINGS=("WEBSITES_PORT=8000" "SCM_DO_BUILD_DURING_DEPLOYMENT=false" "GRANTSCOUT_DB=/home/grantscout/app.sqlite")
# The API key is only needed to REFRESH data on the server. The shipped caches work without it.
[ -n "${SIMPLER_GRANTS_API_KEY:-}" ] && SETTINGS+=("SIMPLER_GRANTS_API_KEY=$SIMPLER_GRANTS_API_KEY")
az webapp config appsettings set -g "$RG" -n "$APP" --settings "${SETTINGS[@]}" -o none

az webapp deploy -g "$RG" -n "$APP" --src-path dist/confluence.zip --type zip --clean true --async true -o none   # dependencies are pre-built into the zip; async avoids the ~4 min request timeout
echo
echo "Deployed: https://$APP.azurewebsites.net   (first start takes 2-4 minutes while dependencies install)"
echo "Logs:     az webapp log tail -g $RG -n $APP"
echo "IMPORTANT: the URL is public until you turn on sign-in. See docs/AZURE.md ('Lock it down')."
