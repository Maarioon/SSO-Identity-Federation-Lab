# SSO-Identity-Federation-Lab: step-by-step guide

> Follow this document from top to bottom and you will have the whole project running on your own machine, understand every moving part, and know exactly what to change to build your own version. Commands are given for **Windows PowerShell** and for **macOS / Linux (bash)** wherever they differ.

## Contents

1. [What you are building](#what-you-are-building)
2. [Prerequisites](#prerequisites)
3. [Get the code](#get-the-code)
4. [Project map: what every file is for](#project-map-what-every-file-is-for)
5. [Set up your local environment](#set-up-your-local-environment)
6. [Build and understand it, step by step](#build-and-understand-it-step-by-step)
7. [Run the local stack](#run-the-local-stack)
8. [Verify it works](#verify-it-works)
9. [How the CI pipeline protects you](#how-the-ci-pipeline-protects-you)
10. [Make it your own](#make-it-your-own)
11. [Troubleshooting](#troubleshooting)
12. [Clean up](#clean-up)
13. [Further reading](#further-reading)

## What you are building

Central SSO for internal tools. Keycloak is the identity provider; applications stop keeping their own passwords and trust it instead. This repo holds the realm definition, the Docker Compose stack for local and staging use, and two reference service providers:

![Architecture](architecture.svg)

*Figure 1: the architecture you will assemble. The same diagram, with a written walkthrough of every box and arrow, is in [architecture.md](architecture.md).*

| | |
|---|---|
| Difficulty | Intermediate |
| Time to reproduce | 1 to 2 hours |
| What you need | Git, Python 3.11+, Docker Desktop (with Compose v2) |
| Cloud cost | Nothing. Everything runs locally. |

**How much has been verified.** The Docker Compose stack is provided as a starting point for a local end-to-end run. Anything not listed here is a design described in the documentation rather than something measured.

## Prerequisites

Install each tool below, then run its check command. Every check should print a version number rather than an error.

| Tool | Windows (PowerShell) | macOS (Homebrew) | Check |
|---|---|---|---|
| Git | `winget install --id Git.Git -e` | `brew install git` | `git --version` |
| Python 3.12+ | `winget install --id Python.Python.3.12 -e` | `brew install python@3.12` | `python --version` |
| Docker Desktop (with Compose v2) | `winget install --id Docker.DockerDesktop -e` | `brew install --cask docker` | `docker compose version` |

On Linux use your package manager (`apt`, `dnf`, ...) or the vendor's download page for the same tools.

## Get the code

```bash
git clone https://github.com/Maarioon/SSO-Identity-Federation-Lab.git
cd SSO-Identity-Federation-Lab
```
Look around before you run anything:

```bash
ls            # macOS / Linux
dir           # Windows
```
## Project map: what every file is for

| Path | What it is |
|---|---|
| `.editorconfig` | Editor formatting rules |
| `.env.example` | Supporting file |
| `.github/workflows/ci.yml` | GitHub Actions pipeline (lint, test, validate on every push and pull request) |
| `.gitignore` | Files Git must never track (virtualenvs, state, secrets) |
| `LICENSE` | MIT license |
| `README.md` | Project overview |
| `docker-compose.yml` | Local stack: postgres, keycloak, grafana, saml-app, edge |
| `docs/architecture.md` | Documentation |
| `docs/architecture.svg` | Architecture diagram (vector) |
| `docs/mfa-and-conditional-access.md` | Documentation |
| `docs/test-plan.md` | Documentation |
| `keycloak/realm-acme.json` | JSON data or policy document |
| `proxy/nginx.conf` | Supporting file |
| `saml-app/Dockerfile` | Container image build |
| `saml-app/app.py` | Minimal SAML 2.0 service provider used to verify Keycloak federation. |
| `saml-app/requirements.txt` | Python dependencies |
| `scripts/decode_saml.py` | Decode and pretty-print a SAMLResponse / SAMLRequest captured from a browser. |

## Set up your local environment

**Step 1. Create an isolated Python environment** so this project's packages do not mix with anything else on your machine.

Windows PowerShell:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```
If PowerShell refuses to run the script, run `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned` once and retry.

macOS / Linux:

```bash
python3 -m venv .venv
source .venv/bin/activate
```
Your prompt now starts with `(.venv)`. Everything you install from here stays inside this folder.

**Step 2. Install the dependencies.**

```bash
pip install pytest
```
**Step 3. Run the tests.** This is the quickest way to prove your environment is correct.

```bash
python -m pytest -v
```
Read the first failure message in the output; it tells you which dependency or setting is missing.

## Build and understand it, step by step

This is the heart of the guide. Each step explains **what** you are building, **why** it is designed that way, and shows the real code from this repository so you can copy the approach for your own project.

### Step 1. Minimal SAML 2.0 service provider used to verify Keycloak federation.

**What and why.** Minimal SAML 2.0 service provider used to verify Keycloak federation.

**Files for this step:** `saml-app/app.py`

`saml-app/app.py` explained: Minimal SAML 2.0 service provider used to verify Keycloak federation.

| Name | Kind | Signature | Notes |
|---|---|---|---|
| `_idp_settings` | def | `(retries: int=30)` | Raises: `RuntimeError(f'cannot load IdP metadata from {IDP_METADATA_URL}: {last}')` |
| `saml_settings` | def | `()` | see source |
| `_auth` | def | `()` | see source |
| `index` | def | `()` | see source |
| `healthz` | def | `()` | see source |
| `login` | def | `()` | see source |
| `acs` | def | `()` | see source |
| `metadata` | def | `()` | see source |
| `logout` | def | `()` | see source |

**Reading guide.** Read the code in this order; each entry says what the function takes, what it decides, what it calls and what it gives back, so you can follow the logic before reading the lines.

- `_idp_settings` (line 18)
  - **Takes** `retries` (`int`)
  - **Calls** `RuntimeError`, `parse_remote`, `sleep`
  - **Returns** `OneLogin_Saml2_IdPMetadataParser.parse_remote(IDP_METADATA_URL, timeou`
  - **Raises** `RuntimeError(f'cannot load IdP metadata from {IDP_METADATA_URL}: {last}')`
- `saml_settings` (line 29)
  - **Decides on** `not hasattr(saml_settings, '_cached')`
  - **Calls** `hasattr`, `_idp_settings`, `merge_settings`
  - **Returns** `saml_settings._cached`
- `_auth` (line 49)
  - **Calls** `OneLogin_Saml2_Auth`, `copy`, `saml_settings`
  - **Returns** `OneLogin_Saml2_Auth(req, saml_settings())`
- `index` (line 73)
  - **Calls** `render_template_string`
  - **Returns** `render_template_string(PAGE, user=session.get('user'), groups=groups, `
- `healthz` (line 80)
  - **Returns** `{'status': 'ok'}`
- `login` (line 85)
  - **Calls** `redirect`, `login`, `_auth`, `url_for`
  - **Returns** `redirect(_auth().login(return_to=url_for('index')))`
- `acs` (line 90)
  - **Decides on** `errors or not auth.is_authenticated()`
  - **Calls** `post`, `_auth`, `process_response`, `get_errors`, `get_nameid`, `redirect`, `url_for`, `is_authenticated`
  - **Returns** `redirect(url_for('index'))`; `({'error': errors, 'reason': auth.get_last_error_reason()}, 403)`
- `metadata` (line 102)
  - **Calls** `OneLogin_Saml2_Settings`, `saml_settings`, `get_sp_metadata`
  - **Returns** `(s.get_sp_metadata(), 200, {'Content-Type': 'text/xml'})`
- `logout` (line 110)
  - **Calls** `clear`, `redirect`, `url_for`
  - **Returns** `redirect(url_for('index'))`

<details>
<summary><code>saml-app/app.py</code> (112 lines) &mdash; click to read the full file</summary>

```python
"""Minimal SAML 2.0 service provider used to verify Keycloak federation."""
import os
import time

from flask import Flask, redirect, render_template_string, request, session, url_for
from onelogin.saml2.auth import OneLogin_Saml2_Auth
from onelogin.saml2.idp_metadata_parser import OneLogin_Saml2_IdPMetadataParser

BASE = os.environ.get("SP_BASE_URL", "http://localhost:5000")
IDP_METADATA_URL = os.environ["IDP_METADATA_URL"]
ADMIN_GROUP = os.environ.get("ADMIN_GROUP", "saml-app-admins")

app = Flask(__name__)
app.secret_key = os.environ["SAML_APP_SECRET_KEY"]
app.config.update(SESSION_COOKIE_HTTPONLY=True, SESSION_COOKIE_SAMESITE="Lax")


def _idp_settings(retries: int = 30):
    last = None
    for _ in range(retries):  # Keycloak may still be importing the realm
        try:
            return OneLogin_Saml2_IdPMetadataParser.parse_remote(IDP_METADATA_URL, timeout=5)
        except Exception as exc:  # noqa: BLE001
            last = exc
            time.sleep(2)
    raise RuntimeError(f"cannot load IdP metadata from {IDP_METADATA_URL}: {last}")


def saml_settings():
    if not hasattr(saml_settings, "_cached"):
        idp = _idp_settings()
        sp = {
            "strict": True,
            "debug": False,
            "sp": {
                "entityId": f"{BASE}/saml/metadata",
                "assertionConsumerService": {
                    "url": f"{BASE}/saml/acs",
                    "binding": "urn:oasis:names:tc:SAML:2.0:bindings:HTTP-POST",
                },
                "NameIDFormat": "urn:oasis:names:tc:SAML:1.1:nameid-format:emailAddress",
            },
            "security": {"wantAssertionsSigned": True, "wantMessagesSigned": False, "authnRequestsSigned": False},
        }
        saml_settings._cached = OneLogin_Saml2_IdPMetadataParser.merge_settings(sp, idp)
    return saml_settings._cached


def _auth():
    req = {
        "https": "on" if request.scheme == "https" else "off",
        "http_host": request.host,
        "script_name": request.path,
        "get_data": request.args.copy(),
        "post_data": request.form.copy(),
    }
    return OneLogin_Saml2_Auth(req, saml_settings())


PAGE = """
<h1>SAML demo app</h1>
{% if user %}
  <p>Signed in as <b>{{ user }}</b> - app role: <b>{{ role }}</b></p>
  <p>Groups: {{ groups|join(", ") or "(none)" }}</p>
  <p><a href="{{ url_for('logout') }}">Sign out</a></p>
{% else %}
  <p><a href="{{ url_for('login') }}">Sign in with SSO</a></p>
{% endif %}
"""


@app.get("/")
def index():
    groups = session.get("groups", [])
    role = "admin" if ADMIN_GROUP in groups else "user"
    return render_template_string(PAGE, user=session.get("user"), groups=groups, role=role)


@app.get("/healthz")
def healthz():
    return {"status": "ok"}


@app.get("/saml/login")
def login():
    return redirect(_auth().login(return_to=url_for("index")))


@app.post("/saml/acs")
def acs():
    auth = _auth()
    auth.process_response()
    errors = auth.get_errors()
    if errors or not auth.is_authenticated():
        return {"error": errors, "reason": auth.get_last_error_reason()}, 403
    session["user"] = auth.get_nameid()
    session["groups"] = auth.get_attributes().get("groups", [])
    return redirect(url_for("index"))


@app.get("/saml/metadata")
def metadata():
    from onelogin.saml2.settings import OneLogin_Saml2_Settings

    s = OneLogin_Saml2_Settings(saml_settings(), sp_validation_only=True)
    return s.get_sp_metadata(), 200, {"Content-Type": "text/xml"}


@app.get("/logout")
def logout():
    session.clear()
    return redirect(url_for("index"))
```

</details>

**Checkpoint 1.** Run `python -m pytest -v` again; the tests that exercise these files must still pass. If a test fails, the failure message names the exact function and the expected value.

### Step 2. Decode and pretty-print a SAMLResponse / SAMLRequest captured from a browser.

**What and why.** Decode and pretty-print a SAMLResponse / SAMLRequest captured from a browser.

**Files for this step:** `scripts/decode_saml.py`

`scripts/decode_saml.py` explained: Decode and pretty-print a SAMLResponse / SAMLRequest captured from a browser. python scripts/decode_saml.py "<base64 string>" python scripts/decode_saml.py --har trace.har Requires: pip install defusedxml

| Name | Kind | Signature | Notes |
|---|---|---|---|
| `decode` | def | `(blob: str) -> str` | see source |
| `from_har` | def | `(path: str)` | see source |

**Reading guide.** Read the code in this order; each entry says what the function takes, what it decides, what it calls and what it gives back, so you can follow the logic before reading the lines.

- `decode` (line 19)
  - **Takes** `blob` (`str`)
  - **Calls** `b64decode`, `toprettyxml`, `unquote_plus`, `decompress`, `parseString`
  - **Returns** `minidom.parseString(raw).toprettyxml(indent='  ')`
- `from_har` (line 28)
  - **Takes** `path` (`str`)
  - **Decides on** `p['name'] in ('SAMLResponse', 'SAMLRequest')`; `q['name'] in ('SAMLResponse', 'SAMLRequest')`
  - **Calls** `load`, `open`

<details>
<summary><code>scripts/decode_saml.py</code> (52 lines) &mdash; click to read the full file</summary>

```python
#!/usr/bin/env python3
"""Decode and pretty-print a SAMLResponse / SAMLRequest captured from a browser.

    python scripts/decode_saml.py "<base64 string>"
    python scripts/decode_saml.py --har trace.har

Requires: pip install defusedxml
"""
import argparse
import base64
import json
import sys
import urllib.parse
import zlib

from defusedxml import minidom  # pip install defusedxml: captured XML is untrusted input


def decode(blob: str) -> str:
    raw = base64.b64decode(urllib.parse.unquote_plus(blob))
    try:  # HTTP-Redirect binding is deflated
        raw = zlib.decompress(raw, -15)
    except zlib.error:
        pass
    return minidom.parseString(raw).toprettyxml(indent="  ")


def from_har(path: str):
    har = json.load(open(path, encoding="utf-8"))
    for entry in har["log"]["entries"]:
        req = entry["request"]
        for p in (req.get("postData") or {}).get("params", []):
            if p["name"] in ("SAMLResponse", "SAMLRequest"):
                yield f"{req['method']} {req['url']} [{p['name']}]", p["value"]
        for q in req.get("queryString", []):
            if q["name"] in ("SAMLResponse", "SAMLRequest"):
                yield f"{req['method']} {req['url'].split('?')[0]} [{q['name']}]", q["value"]


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("blob", nargs="?")
    ap.add_argument("--har")
    a = ap.parse_args()
    if a.har:
        for label, val in from_har(a.har):
            print(f"===== {label}\n{decode(val)}")
    elif a.blob:
        print(decode(a.blob))
    else:
        ap.print_help()
        sys.exit(2)
```

</details>

**Checkpoint 2.** Run `python -m pytest -v` again; the tests that exercise these files must still pass. If a test fails, the failure message names the exact function and the expected value.

### Running the code directly

These modules have a command-line entry point. Run each with `--help` first to see its options (modules without argparse will simply run):

```bash
python -m scripts.decode_saml --help
```

### Environment variables this project reads

Set these in the same terminal before running the commands that need them. Never commit real values.

| Variable | Used in |
|---|---|
| `ADMIN_GROUP` | `saml-app/app.py` |
| `GRAFANA_CLIENT_SECRET` | `docker-compose.yml` |
| `IDP_METADATA_URL` | `saml-app/app.py` |
| `KC_BOOTSTRAP_ADMIN_PASSWORD` | `docker-compose.yml` |
| `KC_BOOTSTRAP_ADMIN_USERNAME` | `docker-compose.yml` |
| `KC_DB_PASSWORD` | `docker-compose.yml` |
| `SAML_APP_SECRET_KEY` | `docker-compose.yml` |
| `SP_BASE_URL` | `saml-app/app.py` |

Windows PowerShell:

```powershell
$env:ADMIN_GROUP = "your-value-here"
$env:GRAFANA_CLIENT_SECRET = "your-value-here"
$env:IDP_METADATA_URL = "your-value-here"
$env:KC_BOOTSTRAP_ADMIN_PASSWORD = "your-value-here"
$env:KC_BOOTSTRAP_ADMIN_USERNAME = "your-value-here"
$env:KC_DB_PASSWORD = "your-value-here"
$env:SAML_APP_SECRET_KEY = "your-value-here"
$env:SP_BASE_URL = "your-value-here"
```
macOS / Linux:

```bash
export ADMIN_GROUP="your-value-here"
export GRAFANA_CLIENT_SECRET="your-value-here"
export IDP_METADATA_URL="your-value-here"
export KC_BOOTSTRAP_ADMIN_PASSWORD="your-value-here"
export KC_BOOTSTRAP_ADMIN_USERNAME="your-value-here"
export KC_DB_PASSWORD="your-value-here"
export SAML_APP_SECRET_KEY="your-value-here"
export SP_BASE_URL="your-value-here"
```
### Commands and notes from the project documentation

These sections come from the project's own README and cover the project-specific commands in the order the author uses them.

**Quick start**

```bash
cp .env.example .env              # set the secrets below; do not commit .env
docker compose up -d --build
```

| Service | URL |
|---|---|
| Keycloak admin console | http://localhost:8081 (bootstrap admin from `.env`) |
| Grafana | http://localhost:3000 (click *Sign in with Keycloak*) |
| SAML app | http://localhost:5000 |

The `acme` realm is imported on first start from [`keycloak/realm-acme.json`](keycloak/realm-acme.json). Two seed users exist (`alice`, `bob`) with a temporary password and a forced password change plus TOTP enrolment at first login.

## Run the local stack

`docker-compose.yml` starts these containers:

| Service | Image |
|---|---|
| `postgres` | `postgres:16-alpine` |
| `keycloak` | `quay.io/keycloak/keycloak:26.0` |
| `grafana` | `grafana/grafana-oss:11.2.0` |
| `saml-app` | `built locally` |
| `edge` | `nginx:1.27-alpine` |

**Step 1. Make sure Docker Desktop is running**, then start the stack in the background:

```bash
docker compose up -d
```
**Step 2. Check that every container is healthy** (wait until `STATUS` says `Up` or `healthy`):

```bash
docker compose ps
```
**Step 3. Read the logs** of any service that is not `Up`:

```bash
docker compose logs --tail=100 <service-name>
```
**Step 4. Stop and remove everything when you are done** (add `-v` to also delete stored data):

```bash
docker compose down
```
<details>
<summary><code>docker-compose.yml</code> (91 lines) &mdash; click to read the full file</summary>

```yaml
name: sso-lab

services:
  postgres:
    image: postgres:16-alpine
    environment:
      POSTGRES_DB: keycloak
      POSTGRES_USER: keycloak
      POSTGRES_PASSWORD: ${KC_DB_PASSWORD:?set KC_DB_PASSWORD in .env}
    volumes:
      - kc-db:/var/lib/postgresql/data
    healthcheck:
      test: ["CMD-SHELL", "pg_isready -U keycloak"]
      interval: 5s
      timeout: 3s
      retries: 10
    networks: [sso-net]

  keycloak:
    image: quay.io/keycloak/keycloak:26.0
    command: ["start-dev", "--import-realm"]
    environment:
      KC_DB: postgres
      KC_DB_URL: jdbc:postgresql://postgres:5432/keycloak
      KC_DB_USERNAME: keycloak
      KC_DB_PASSWORD: ${KC_DB_PASSWORD}
      KC_HOSTNAME: http://localhost:8081
      KC_HOSTNAME_BACKCHANNEL_DYNAMIC: "true"
      KC_HTTP_ENABLED: "true"
      KC_HEALTH_ENABLED: "true"
      KC_BOOTSTRAP_ADMIN_USERNAME: ${KC_BOOTSTRAP_ADMIN_USERNAME:-admin}
      KC_BOOTSTRAP_ADMIN_PASSWORD: ${KC_BOOTSTRAP_ADMIN_PASSWORD:?set KC_BOOTSTRAP_ADMIN_PASSWORD in .env}
      GRAFANA_CLIENT_SECRET: ${GRAFANA_CLIENT_SECRET:?set GRAFANA_CLIENT_SECRET in .env}
    volumes:
      - ./keycloak/realm-acme.json:/opt/keycloak/data/import/realm-acme.json:ro
    ports:
      - "8081:8080"
    depends_on:
      postgres:
        condition: service_healthy
    networks: [sso-net]

  grafana:
    image: grafana/grafana-oss:11.2.0
    environment:
      GF_SERVER_ROOT_URL: http://localhost:3000
      GF_AUTH_DISABLE_LOGIN_FORM: "false"
      GF_AUTH_GENERIC_OAUTH_ENABLED: "true"
      GF_AUTH_GENERIC_OAUTH_NAME: Keycloak
      GF_AUTH_GENERIC_OAUTH_CLIENT_ID: grafana
      GF_AUTH_GENERIC_OAUTH_CLIENT_SECRET: ${GRAFANA_CLIENT_SECRET}
      GF_AUTH_GENERIC_OAUTH_SCOPES: openid profile email
      GF_AUTH_GENERIC_OAUTH_USE_PKCE: "true"
      GF_AUTH_GENERIC_OAUTH_AUTH_URL: http://localhost:8081/realms/acme/protocol/openid-connect/auth
      GF_AUTH_GENERIC_OAUTH_TOKEN_URL: http://keycloak:8080/realms/acme/protocol/openid-connect/token
      GF_AUTH_GENERIC_OAUTH_API_URL: http://keycloak:8080/realms/acme/protocol/openid-connect/userinfo
      GF_AUTH_GENERIC_OAUTH_SIGNOUT_REDIRECT_URL: http://localhost:8081/realms/acme/protocol/openid-connect/logout?post_logout_redirect_uri=http%3A%2F%2Flocalhost%3A3000%2Flogin&client_id=grafana
      GF_AUTH_GENERIC_OAUTH_LOGIN_ATTRIBUTE_PATH: preferred_username
      GF_AUTH_GENERIC_OAUTH_ROLE_ATTRIBUTE_PATH: "contains(groups[*], 'grafana-admins') && 'Admin' || contains(groups[*], 'grafana-editors') && 'Editor' || 'Viewer'"
      GF_AUTH_GENERIC_OAUTH_ALLOW_ASSIGN_GRAFANA_ADMIN: "false"
    ports:
      - "3000:3000"
    depends_on: [keycloak]
    networks: [sso-net]

  saml-app:
    build: ./saml-app
    environment:
      SAML_APP_SECRET_KEY: ${SAML_APP_SECRET_KEY:?set SAML_APP_SECRET_KEY in .env}
      SP_BASE_URL: http://localhost:5000
      IDP_METADATA_URL: http://keycloak:8080/realms/acme/protocol/saml/descriptor
    ports:
      - "5000:5000"
    depends_on: [keycloak]
    networks: [sso-net]

  edge:
    profiles: ["edge"]
    image: nginx:1.27-alpine
    volumes:
      - ./proxy/nginx.conf:/etc/nginx/conf.d/default.conf:ro
    ports:
      - "8080:80"
    depends_on: [keycloak]
    networks: [sso-net]

volumes:
  kc-db:

networks:
  sso-net:
```

</details>

## Verify it works

This repository is mostly configuration, so verification is done with the tool's own checks: run the commands in the earlier steps and confirm each reports success.

## How the CI pipeline protects you

`.github/workflows/ci.yml` runs automatically on every push and pull request on GitHub, so nobody can merge code that breaks the checks. Its steps, in order:

1. **Realm JSON parses**: `python -c "import json,sys; json.load(open('keycloak/realm-acme.json'))"`
2. **Python syntax**: `python -m py_compile saml-app/app.py scripts/decode_saml.py`
3. **Compose file is valid**: `|`
4. **nginx config is valid**: `docker run --rm -v "$PWD/proxy/nginx.conf:/etc/nginx/conf.d/default.conf:ro" --add-host keycloak:127`

Open the **Actions** tab of your fork to watch it run. A red cross means a step failed; click it to read the log, fix the cause locally with the same command, and push again.

<details>
<summary><code>.github/workflows/ci.yml</code> (27 lines) &mdash; click to read the full file</summary>

```yaml
name: ci

on:
  pull_request:
  push:
    branches: [main]

permissions:
  contents: read

jobs:
  validate:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - name: Realm JSON parses
        run: python -c "import json,sys; json.load(open('keycloak/realm-acme.json'))"
      - name: Python syntax
        run: python -m py_compile saml-app/app.py scripts/decode_saml.py
      - name: Compose file is valid
        run: |
          cp .env.example .env
          sed -i 's/=$/=ci-placeholder/' .env
          docker compose config -q
          docker compose --profile edge config -q
      - name: nginx config is valid
        run: docker run --rm -v "$PWD/proxy/nginx.conf:/etc/nginx/conf.d/default.conf:ro" --add-host keycloak:127.0.0.1 nginx:1.27-alpine nginx -t
```

</details>

## Make it your own

Follow this checklist to turn the project into your own, not a copy of mine:

1. **Fork or copy.** Click *Fork* on GitHub (or `git clone` then delete `.git` and run `git init`) so history starts clean.
2. **Rename identifiers.** Search for the project's resource and package names and replace them with yours: `git grep -n "<old-name>"`.
3. **Swap the inputs.** Replace sample data and config values with your own sources, keeping the data shapes the tests expect.
4. **Change one behaviour at a time.** Write or edit a test first, watch it fail, change the code until it passes.
5. **Keep the tests green.** They are your safety net when you change thresholds, schemas or rules.
6. **Update the diagram** in `docs/architecture.svg` and the notes in `docs/architecture.md` whenever the design changes, so the documentation stays true.
7. **Never commit secrets or account IDs.** Use environment variables or a secret manager; `.gitignore` already excludes common secret files.

## Troubleshooting

| Symptom | Likely cause | Fix |
|---|---|---|
| `python` is not recognized | Python not on PATH | Reinstall and tick *Add python.exe to PATH*; or use `py` on Windows |
| `ModuleNotFoundError` when running tests | Virtual environment not active or dependencies not installed | Activate `.venv`, then re-run the install command |
| PowerShell: *running scripts is disabled* | Execution policy | `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned` |
| `pytest` collects 0 tests | Wrong directory | Run it from the repository root, where `conftest.py` lives |
| `Cannot connect to the Docker daemon` | Docker Desktop not running | Start it and wait for the whale icon to settle |
| Port already allocated | Another program uses the port | Stop it or change the left side of the port mapping |
| Container keeps restarting | Dependency not ready or bad config | `docker compose logs <service>` |

## Clean up

```bash
docker compose down -v
```
Leave the Python environment with `deactivate` and delete the `.venv` folder when you no longer need it.

## Further reading

- [Keycloak documentation](https://www.keycloak.org/documentation)
- [pytest documentation](https://docs.pytest.org/)
- [GitHub Actions documentation](https://docs.github.com/actions)

- Architecture write-up for this repo: [architecture.md](architecture.md)

