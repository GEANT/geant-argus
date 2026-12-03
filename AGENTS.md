# AGENTS.md

## Project shape

- This is a customization layer on top of [Argus](https://github.com/Uninett/Argus/), not a standalone Django project. Most UI, API, and settings behavior comes from `argus-server[htmx]` (`argus.site`, `argus.htmx`).
- Source is under `src/`; `setup.py` uses `package_dir={"": "src"}`. Django app names therefore include the outer package prefix, e.g. `geant_argus.geant_argus`, `geant_argus.blacklist`, `geant_argus.argus_site`.
- Customizations are primarily template overrides. Apps are prepended to `INSTALLED_APPS` in `src/geant_argus/settings/base.py`, and `TEMPLATES[0]["DIRS"]` is emptied so Django resolves templates in app `templates/` directories. To override an Argus template, create the same relative path under `src/geant_argus/geant_argus/templates/`.
- `src/geant_argus/argus_site/apps.py` exists only so `argus.site`'s templates resolve as an installed app. Do not remove it without understanding template resolution.
- `GeantConfig.ready()` (`src/geant_argus/geant_argus/apps.py`) monkey-patches `argus.htmx` incident bulk actions and loads `config.json`. UI code is tightly coupled to the installed Argus version; check the upstream template/view before changing overrides.
- Root URL config is `geant_argus.urls`; Geant routes are added before the default `argus.htmx` routes.

## Setup

- Use Python 3.11 for the tox environment. Install both dependency sets: `pip install -r requirements.txt` then `pip install -e '.[dev]'` (quote the brackets under zsh). `requirements.txt` contains test-only packages (`pytest-env`, `responses`) that `setup.py`'s `dev` extra lacks; without `pytest-env`, the `DJANGO_SETTINGS_MODULE` in `pyproject.toml` is not applied.
- Bootstrap local files with `make initialize-repo`. This copies `cmd.sh-template` → `cmd.sh`, `config-example.json` → `config.json`, downloads the pinned Tailwind CLI, and builds CSS. `cmd.sh`, `config.json`, and generated Tailwind files are gitignored.
- Start PostgreSQL with `docker compose -f postgres-compose.yml up -d`, then:
  ```bash
  ./cmd.sh migrate
  ./cmd.sh initial_setup
  ./cmd.sh create_fake_incident --metadata-file metadata.sample.json
  ./cmd.sh runserver
  ```
- `./cmd.sh` sets `DJANGO_SETTINGS_MODULE=geant_argus.settings.dev` and other local env vars. `manage.py` also defaults to the dev settings.
- `config.json` is schema-validated at startup when `CONFIG_FILENAME` is set (as in `cmd.sh`); `SEND_EXPIRED_BLACKLISTS_EMAILS_TO` is required. See `src/geant_argus/settings/config.py`.
- Full demo: `docker compose up` (UI on `:8000`, vanilla Argus on `:8001`). The image copies `demo/settings.py` to `settings/demo.py` and imports `demo/incidents/*.json` into the database. `docker compose exec -t argus ./initialize-db.py --force` purges the public schema and reinitializes; do not point it at a non-demo database.

## Checks and tests

- Canonical verification is `tox` (Python 3.11). It runs `black --check .`, `flake8 src/`, `djlint --reformat`, then coverage + pytest.
- `djlint --reformat` rewrites templates instead of only checking them. Expect formatting changes, and inspect them before committing.
- For a focused run, use pytest directly, e.g. `pytest test/test_auth.py::test_get_groups_from_entitlements`, or pass tests through tox: `tox -- test/test_auth.py::test_get_groups_from_entitlements`.
- Tests use `test.settings` (which imports `geant_argus.settings.dev`). `pyproject.toml` sets the settings module for pytest.
- Postgres for tests is started in Docker by `pytest-docker` unless `DATABASE_URL` is already set. The compose project is pinned to `geant-argus-test-compose` and creates/destroys a `postgres:16` container, so Docker must be running and the first test run is slow.
- Formatting rules: Black line length 99 and migrations excluded; flake8 max line length 99 with `E203,E701,W605` ignored.

## Tailwind / frontend

- UI is server-rendered htmx + Hyperscript. There is no JavaScript build or JS test suite.
- Do not hand-edit generated files: `tailwindcss/tailwind.config.js`, `tailwindcss/geant.base.css`, or `src/geant_argus/geant_argus/static/geant.css`. Edit the template/snippets and regenerate.
- Use `make watch-tailwind` while developing. `make css` generates the tracked, minified `src/geant_argus/geant_argus/static/geant.min.css`; production uses that file.
- Any template or Tailwind config change must include the regenerated `geant.min.css`. The pre-commit hook runs `make css` automatically.
- The Tailwind config template is `src/geant_argus/geant_argus/templates/tailwind/tailwind.config.js`; custom CSS snippets are in `src/geant_argus/geant_argus/tailwindcss/` (filename order controls inclusion order).

## Domain invariants

- Incident metadata is validated against `src/geant_argus/geant_argus/metadata/schema.py` (`v0a5` and `v1` share the v1 schema). The middleware rejects invalid JSON writes to `IncidentViewSet`, and `demo/initialize-db.py` uses the same validator.
- `comment` is required in metadata even though it may be null; filtering depends on it. Add or rename metadata fields in the schema, demo fixtures, and relevant tests together.
- Demo incident payloads live in `demo/incidents/` and must include the schema version and required fields.
- Local back-synchronization to the Alarms API is disabled by `cmd.sh` via `DASHBOARD_ALARMS_DISABLE_SYNCHRONIZATION=1`. Write actions normally call that API before updating Argus.
- The test/Docker environment pins `argus-server==2.0.0` in `requirements.txt`, while `setup.py` only requires `argus-server>=1.36.0`. Use the requirements pin for parity, and update both when upgrading Argus.
- Django is declared as `Django~=5.2.20` in both `requirements.txt` and `setup.py`, i.e. at least 5.2.20 but below 5.3. `argus-server==2.0.0` itself requires `django>=5.2,<6.0`. Raise this floor when picking up Django patch/security releases; existing environments only move when the geant-argus version is reinstalled.

## More context

- `DEVELOPMENT.md` explains the customization techniques (settings, template overrides, template tags, middleware, migrations, table columns, filter backend).
- `docs/source/development.rst` covers local setup and testing; `docs/source/dependencies.rst` covers the generated Tailwind setup.
- Architecture and back-synchronization behavior are documented in `docs/source/architecture.rst`.

## Maintaining this file

- Keep this file up to date whenever relevant changes are made to setup, commands, dependencies, architecture, build/test tooling, or project conventions.
