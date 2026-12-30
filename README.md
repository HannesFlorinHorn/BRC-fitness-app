# BRC Training Tracker

A small web app for a training group of about 10 athletes. Athletes log their gym sessions (exercises, sets, weight, reps) on their phone while they train, and the app suggests their next weights from Methode 1 and 2. The coach can see everyone's data.

A private project for the BRC training group, not run by the Berliner Ruder-Club.

<p>
  <img src="static/img/landing/session-log.jpg" width="240" alt="A running session with its exercises and logged sets">
  <img src="static/img/landing/sets.jpg" width="240" alt="The sets page of a Methode 2 exercise with today's target">
  <img src="static/img/landing/history.jpg" width="240" alt="The history with sessions listed by date">
</p>

## Features

- Email login. Athletes register themselves with a club code (or an invite link that fills it in).
- Start a session from a club plan, your own plan, or empty. Add exercises from the catalog and change their order.
- Log sets as you train. After each saved set, the form comes back prefilled with the next one.
- Methode 1 and 2 built in: target reps and weights worked out from your last sessions, including deload weeks ([rules](docs/METHODE_RULES.md)).
- History of all your sessions with every set.
- Athletes see only their own data. The coach reads everything through the Django admin.
- Mobile first: built for a 390 px phone and one-handed use.

## Tech stack

- Python and Django with server-rendered templates. Moving to a React app with a JSON API (Django REST Framework) during Milestone 2.2, see `ROADMAP.md`.
- SQLite in WAL mode
- Pico.css plus a small `custom.css` with the [design tokens](docs/design/DESIGN.md)
- WhiteNoise for static files, Gunicorn behind nginx in production

## Quick start

```sh
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
python manage.py migrate
python manage.py createsuperuser
python manage.py runserver        # http://127.0.0.1:8000
```

To try it on a phone in the same Wi-Fi network, add your computer's LAN address to `ALLOWED_HOSTS` in `.env` and run `python manage.py runserver 0.0.0.0:8000`.

## Configuration

All settings come from environment variables (`.env`). Missing values fall back to safe production defaults. See [`.env.example`](.env.example) for every variable.

| Variable | Purpose |
| --- | --- |
| `SECRET_KEY` | Django secret key. With `DEBUG=false` the app refuses to start with a weak one. |
| `DEBUG` | `true` for local development only |
| `ALLOWED_HOSTS` | Comma-separated host names |
| `CSRF_TRUSTED_ORIGINS` | HTTPS origins, needed in production |
| `DATABASE_PATH` | Location of the SQLite file (default: `db.sqlite3` in the project folder) |
| `REGISTRATION_CODE` | Club code for `/register/`. Empty means registration is closed. |
| `SESSION_COOKIE_SECURE`, `CSRF_COOKIE_SECURE`, `SECURE_SSL_REDIRECT` | Set to `false` locally (plain HTTP). Leave unset in production. |
| `GUNICORN_WORKERS` | Number of Gunicorn workers (default 2) |

## Tests

```sh
pytest
python manage.py makemigrations --check
```

The suite includes a test proving that one athlete cannot read, edit or delete another athlete's data, through the pages or by direct URLs. It also runs Django's deploy checks with production settings.

## Project layout

| Path | Contents |
| --- | --- |
| `accounts/` | Custom user model (email login), registration, login lifetime |
| `training/` | Plans, sessions, sets, Methode logic (`methode.py`, `services.py`) |
| `config/` | Django settings, URLs, Gunicorn config |
| `templates/`, `static/` | Shared templates, CSS, fonts, images |
| `deploy/` | Server update script |
| `docs/` | Methode rules and design tokens |

## Deployment

Production runs Gunicorn (`gunicorn -c config/gunicorn.conf.py`) behind an nginx reverse proxy that handles HTTPS. Gunicorn must only be reachable through nginx. With `DEBUG=false`, run `python manage.py collectstatic --noinput` before starting.

`deploy/deploy.sh` updates the server. It backs up the database, pulls, installs, migrates, collects static files, restarts the service and checks that the login page responds.

To back up the database while the app is running, use SQLite's backup command. Do not use `cp`, because in WAL mode the latest saves may still be in the `-wal` file:

```sh
sqlite3 db.sqlite3 ".backup 'backup.sqlite3'"
```
