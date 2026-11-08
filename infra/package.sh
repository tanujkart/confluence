#!/bin/bash
# Build dist/confluence.zip containing only what the deployed app needs (no videos, decks, raw PDFs, tests, secrets).
set -euo pipefail
cd "$(dirname "$0")/.."
rm -rf dist && mkdir -p dist/stage/data/cache
cp app.py startup.sh dist/stage/
cp requirements-azure.txt dist/stage/requirements.txt          # App Service installs requirements.txt at the root
cp -r grantscout .streamlit dist/stage/
cp -r data/agencies dist/stage/data/
cp data/eval_summary.json dist/stage/data/
cp data/cache/live_opps.json data/cache/hist_opps.json data/cache/awards_raw.json dist/stage/data/cache/
find dist/stage -name "__pycache__" -type d -prune -exec rm -rf {} +
# Pre-install Linux (Azure App Service, Python 3.12, x86_64) wheels so Azure never has to run a slow build.
# Cross-install from macOS: wheels only, no source builds. startup.sh puts this folder on PYTHONPATH.
python3 -m pip install -q --target dist/stage/.python_packages/lib/site-packages \
  --platform manylinux2014_x86_64 --platform manylinux_2_17_x86_64 --platform manylinux_2_28_x86_64 \
  --python-version 3.12 --implementation cp --abi cp312 --only-binary=:all: -r requirements-azure.txt
# Slim the package: drop test suites, C headers and type stubs (never imported at runtime). Keeps the zip under
# Cloud Shell's 100 MB upload limit. Folders named "testing" are deliberately kept: some libraries import them.
SITE=dist/stage/.python_packages/lib/site-packages
find "$SITE" -type d \( -name tests -o -name test \) -prune -exec rm -rf {} +
find "$SITE" -type d -name include -prune -exec rm -rf {} +
find "$SITE" \( -name "*.pyi" -o -name "*.a" \) -delete
printf '[config]\nSCM_DO_BUILD_DURING_DEPLOYMENT=false\n' > dist/stage/.deployment      # tell Kudu: do not build, just unpack
find dist/stage -name "__pycache__" -type d -prune -exec rm -rf {} +
(cd dist/stage && zip -qr ../confluence.zip .)
echo "built dist/confluence.zip ($(du -h dist/confluence.zip | cut -f1))"
grep -rIl "SIMPLER_GRANTS_API_KEY=." dist/stage 2>/dev/null && { echo "ERROR: a key leaked into the package"; exit 1; } || true
