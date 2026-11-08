# Deploying Confluence to Azure App Service

Target: one Linux App Service running the Streamlit app. Data ships inside the package (JSON caches, agency
profiles, evaluation numbers). App state (votes, claims, project needs) is SQLite on App Service's persistent `/home` volume.

## Deployed (2026-11-07)

Live at https://confluence-unc-fdb8dkfygthzhnex.eastus2-01.azurewebsites.net (subscription `unc-sdis-solveathon-team09`,
resource group `confluence-rg`, app `confluence-unc`, B1 Linux, Python 3.12, East US 2). What worked, from the laptop CLI after `az login`:

```
az webapp stop  -g confluence-rg -n confluence-unc && az webapp start -g confluence-rg -n confluence-unc
az webapp config appsettings set -g confluence-rg -n confluence-unc --settings WEBSITES_PORT=8000 SCM_DO_BUILD_DURING_DEPLOYMENT=false GRANTSCOUT_DB=/home/grantscout/app.sqlite
az webapp config set -g confluence-rg -n confluence-unc --startup-file "bash startup.sh" --always-on true --web-sockets-enabled true
./infra/package.sh
az webapp deploy -g confluence-rg -n confluence-unc --src-path dist/confluence.zip --type zip --clean true --async true
```

**Always deploy with `--clean true`.** If a server-side (Oryx) build ever ran, it leaves `output.tar.zst` in `/home/site/wwwroot`, and the container
prefers that packaged copy over newly deployed files, so redeploys appear to succeed but keep serving the OLD app.
Check what is really live by loading the site fresh and looking for a recent UI change.

The deploy itself takes ~3 minutes on the server; the first page view after a restart can take a minute or two.
The app is public until sign-in is enabled (see below); consider that judges will not have UNC accounts.

## What was verified, and what was not

Verified locally: the packaged zip unpacks into a clean directory, installs from `requirements-azure.txt` into a fresh
virtual environment, and boots with `startup.sh` from an unrelated working directory (health check ok, page renders the
packaged data, SQLite created at the configured path). 36 tests pass.

NOT verified: `infra/deploy.sh` has never been run against a real subscription, because the Azure CLI was not available
where it was written. Expect to fix small things on the first run (resource names, region/SKU quota, runtime string).

## Why the zip is ~160 MB

The package ships its Python dependencies pre-installed for Azure's Linux machines (`infra/package.sh`, `.python_packages/`),
and `SCM_DO_BUILD_DURING_DEPLOYMENT` is false. Letting Azure build on a B1 plan hung for 13+ minutes (Oryx stuck at
"Running oryx build...", the deploy request returned 504). If you ever see that again, stop and start the web app, then redeploy with `--async true`.

Cloud Shell refuses uploads over 100 MB and the zip is ~147 MB. Split it (`split -b 80m confluence.zip confluence.zip.part-`),
upload the parts, then rejoin in Cloud Shell: `cat ~/confluence.zip.part-* > ~/confluence.zip` and compare `sha256sum`.

## One-time setup (your laptop)

```
brew install azure-cli
az login                              # use the account the organizers gave you
az account list -o table              # find the competition subscription
az account set --subscription "<subscription id or name>"
```

## Deploy

```
SIMPLER_GRANTS_API_KEY=<your key> ./infra/deploy.sh rg-confluence confluence-unc eastus
```

The app name must be globally unique; it becomes `https://<name>.azurewebsites.net`. First start takes 2-4 minutes
while Azure installs dependencies. Watch it with `az webapp log tail -g rg-confluence -n <name>`.

The API key is optional at deploy time. The shipped data caches work without it; the key is only needed to refresh data on the server.

## Lock it down (do this before the demo URL is shared)

The URL is public by default. The app handles state-agency workflow data, so require sign-in:

Portal, App Service, Authentication, Add identity provider, Microsoft, "Require authentication". If your competition tenant
blocks app registrations, ask the organizers for a tenant admin or restrict access by IP under Networking instead.

`--server.enableCORS=false` and `--server.enableXsrfProtection=false` are set in `startup.sh` because App Service proxies
the websocket; sign-in is what protects the app, so do not skip it.

## Refreshing data

Locally: `PYTHONPATH=. python -m grantscout.refresh` (pulls live + historical grants and rebuilds `data/eval_summary.json`),
then `./infra/package.sh` and `az webapp deploy -g rg-confluence -n <name> --src-path dist/confluence.zip --type zip`.
A scheduled server-side refresh (WebJob or Functions timer using the key app setting) is a sensible next step, not built yet.

## Things to know

* Keep the plan at one instance. SQLite is not safe across multiple instances; move state to Azure SQL or Postgres to scale out.
* B1 is the cheapest plan that supports Always On. Delete the resource group when done: `az group delete -n rg-confluence`.
* Secrets: the key lives only in App Settings. For a stronger setup, store it in Key Vault and reference it with `@Microsoft.KeyVault(...)`.
* Docker alternative: `docker build -t confluence .` then run on App Service for Containers or Container Apps.
* The scorer is TF-IDF, so there is no Azure OpenAI dependency. Swapping in Azure OpenAI embeddings only touches `grantscout/scoring.py`.
