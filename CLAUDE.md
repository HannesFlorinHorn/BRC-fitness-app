# Training Tracker

Small Django web app for a training group (about 10 people). Athletes log training sessions (exercises, sets, weight, reps) in their phone browser and review their history. The coach can see everyone's data. The app collects real data during the season, so protecting that data matters more than adding features.

## Read first

- `ROADMAP.md`: current milestone, task checklist and decisions log. Work only on the current milestone. Tick items off when they are done and add new decisions to the log.
- `docs/METHODE_RULES.md`: the rules of Methode 1 and 2 and how the app applies them. Read it before touching `training/methode.py` or the sets page.
- `docs/design/DESIGN.md`: design tokens and rules exported from Google Stitch (colors, fonts, spacing). Read it before touching any template or CSS. Screen mockups (HTML from Stitch, German placeholder text) are in `docs/design/screen_exploration/`. They show more than Milestone 1.1 needs; build only what the current milestone lists.

## Stack (Milestone 1)

- Python + Django, server-rendered pages (Django templates and forms).
- Milestone 2.2 replaces the training pages step by step with a React app at `/app/`, fed by a JSON API at `/api/` (Django REST Framework). The plan and its phases are in `ROADMAP.md`. Landing page, login, registration, legal pages, error pages and admin stay Django pages. The logic stays in Python (`training/methode.py`, `training/services.py`); React never calculates suggestions. The API accepts only the Django session cookie (no tokens, no password login), keeps CSRF checks on every request that changes data, and answers 403 JSON instead of redirecting to the login page. The old pages keep working until the switch is done.
- Database: **SQLite** (one file, `db.sqlite3`, never committed to Git; `DATABASE_PATH` moves it, e.g. outside the project folder on the server). WAL mode, so `db.sqlite3-wal` and `db.sqlite3-shm` belong to it.
- Login: Django's built-in auth with a custom user model (`accounts.User`, email as the login field, no username). Accounts are created by the owner in the Django admin or by the athletes themselves on `/register/` with the club code (`REGISTRATION_CODE` in `.env`; empty = registration closed). The invite link `/register/?code=...` fills the code in. New accounts are active athletes at once, never staff; consent to the privacy notice is a required checkbox and is not stored. No email sending.
- Styling: Pico.css (a single CSS file) plus a small `static/css/custom.css` that applies the design tokens. No JS build step.
- Static files: WhiteNoise serves them with DEBUG off, from `staticfiles/` (fingerprinted names). Run `collectstatic` before every start with DEBUG off, or every page fails with "Missing staticfiles manifest entry".
- Settings via environment variables (`.env`, gitignored; keep `.env.example` up to date).
- Production server: Gunicorn, settings in `config/gunicorn.conf.py` (2 workers by default, `GUNICORN_WORKERS`). `runserver` is for development only.
- Hosting: see Production below. Later: Raspberry Pi (`ROADMAP.md`).

## Out of scope until the roadmap says so

Tailwind build, service worker, offline sync, PWA install features (web app manifest), Postgres, Docker. If a task seems to need one of these, stop and ask. Allowed since 2.1: the `apple-touch-icon` and the home screen instructions on the landing page. Allowed since 2.2: Django REST Framework and React. The frontend tooling (Vite, TypeScript, where it is built) is decided when planning phase 2; ask before adding any of it.

## Data model

All primary keys of Session, SessionExercise and ExerciseSet are UUIDs (cheap now, and it prevents duplicate uploads if offline sync is added later).

- `User` (custom, in `accounts`): email is the login field. Created before the first migration so it never has to be swapped later.
- `Category`: name (seed data: legs, arms, core). The muscle group of an exercise; used to label sessions and group the exercise picker. Not a plan.
- `Exercise` (catalog): name (unique), category, method (1, 2 or empty when no Methode applies), tracking (`sets` = weight × reps, `check` = tick when done, e.g. Planks, Abs), is_active. Logged exercises are never deleted; the coach deactivates them instead. Managed in the admin. Athletes pick from this list rather than typing free text, so progress data stays clean. The method is fixed per exercise and set by the owner/coach; athletes never choose it.
- `Plan` (session template): name, owner (FK to user; empty = club plan), is_active. Club plans (seed: Legs, Arms, Core) are maintained by the coach in the admin; athletes can build their own. Read plans with `Plan.objects.visible_to(user)` and edit only `Plan.objects.owned_by(user)`.
- `PlanExercise`: plan, exercise, position. The same exercise can appear in any number of plans.
- `Session`: athlete (FK to user), date, notes, created_at, finished_at (empty while the session is still running), is_deload (chosen by the athlete at the start, see Methode). No stored categories and no title: the label is derived from the categories of its exercises (e.g. "Legs · Arms").
- `SessionExercise`: session, exercise, order (athletes may swap it), method, is_done (ticked by the athlete for `check` exercises; ticked automatically for Methode exercises after Set 4 (Methode 1) or Set 2 (Methode 2), unticked if a set is deleted below that; exercises without a Methode are never marked done). `method` is a snapshot copied automatically from the exercise when it is logged (never chosen by the athlete), so changing a catalog exercise's Methode does not rewrite past sessions. For Methode 2, `target_reps` and `target_weight` store the plan of the day when the first set is saved (also never chosen by the athlete); the next session is worked out from it.
- `ExerciseSet`: session_exercise, number, weight_kg (decimal), reps (positive integer)

Do not name a model `Set` (it clashes with Python's `set`).

## Roles and permissions

- Athlete: sees and edits only their own sessions. Every athlete-facing query must filter by `request.user`, in pages and API endpoints alike. Never fetch a Session, SessionExercise, ExerciseSet or Plan by id alone. Athletes can read club plans but not change them.
- Coach: has two accounts. A normal athlete account for their own training, and a staff account that reads everything through the Django admin. No coach pages yet.
- Staff accounts are read-only in athlete pages: they cannot start or log sessions. Only the owner changes roles, in the admin.
- Keep at least one automated test proving that athlete A cannot read, edit or delete athlete B's data (page and direct-URL access, and every API endpoint). Run it before every commit.

## Commands

```
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
python manage.py migrate
python manage.py createsuperuser
python manage.py runserver            # http://127.0.0.1:8000
python manage.py runserver 0.0.0.0:8000   # to test from a phone on the same Wi-Fi (see below)
python manage.py collectstatic --noinput   # before running with DEBUG=false
gunicorn -c config/gunicorn.conf.py        # production server (DEBUG=false), port 8000
pytest
python manage.py makemigrations --check   # must pass before committing
```

Testing on a phone in the local network (local `db.sqlite3` with test accounts only, never the server's data):

```
ipconfig getifaddr en0                     # the Mac's Wi-Fi address, e.g. 192.168.1.20 (empty? try en1)
# in .env: add it to ALLOWED_HOSTS, e.g. ALLOWED_HOSTS=localhost,127.0.0.1,192.168.1.20
# keep DEBUG=true and SESSION_COOKIE_SECURE / CSRF_COOKIE_SECURE / SECURE_SSL_REDIRECT=false (plain http)
python manage.py runserver 0.0.0.0:8000
# on the phone (same Wi-Fi, no guest network, VPN off): http://192.168.1.20:8000
# to test registration: REGISTRATION_CODE=test in .env, restart, open http://192.168.1.20:8000/register/?code=test
```

If the phone cannot connect, allow incoming connections for Python when macOS asks (System Settings → Network → Firewall). The address can change after reconnecting to the Wi-Fi; then update `ALLOWED_HOSTS` and restart.

SQLite backup (safe while the app runs): `sqlite3 db.sqlite3 ".backup 'backup.sqlite3'"`. Do not copy the file with `cp` while the app is running: in WAL mode the latest saves can still be in `db.sqlite3-wal`.

Logs: warnings and errors (server errors, Methode fallbacks, security warnings) go to the console: the `runserver` terminal locally, `journalctl -u brc-training` on the server. Requests are logged by the friend's nginx, not by the app. 404s are not logged.

## Production

- Runs in an LXD container on a friend's NAS (user `trainer`, checkout `/home/trainer/BRC-fitness-app`, virtualenv `venv/`). The friend's nginx on the NAS handles HTTPS for a DuckDNS domain and forwards to Gunicorn in the container. The domain name stays out of the repo (only in the server's `.env`). Registration is open only while the server's `.env` sets `REGISTRATION_CODE`; to close it or replace a leaked code, change it there and restart.
- Gunicorn runs as the systemd service `brc-training` (starts on boot, restarts after a crash).
- The server holds the **real database** (path in the server's `.env`, `DATABASE_PATH`). The laptop copy in `~/Projects/Data` is out of date: never start `run_training.sh` again, and never develop or test against either copy.
- Updating the server: `~/BRC-fitness-app/deploy/deploy.sh` as user `trainer`. It refuses local changes on the server, stops if there is nothing new (`--now` runs anyway), backs up the database to `~/backups` (`python manage.py backup_db`, last 2 kept; it stops if the database file is missing or empty, e.g. when the service gets `DATABASE_PATH` from somewhere else than `.env`), pulls fast-forward only, installs, migrates, collects static files, checks the settings, restarts `brc-training` (asks for the sudo password) and tests that the login page answers 200. On a failure it prints how to go back. If `GUNICORN_BIND` moves away from port 8000 on all addresses, set `SMOKE_URL` for it.
- Logs: `journalctl -u brc-training -f`.

## Rules for working in this repo

- Before writing any code, present a short plan to the owner and wait for their approval. Then work in small steps. Commit after each working step with a clear message.
- Run `pytest` and `makemigrations --check` before saying a task is done.
- Never edit an existing migration after it was applied to data that matters. Add a new one.
- Ask before adding any dependency. Keep `requirements.txt` pinned.
- Never commit secrets, `.env`, `db.sqlite3` or backups.
- Logins expire after inactivity: 30 minutes for staff accounts, 7 days for athletes, restarted by every request (`accounts/session_lifetime.py`, `STAFF_SESSION_AGE` and `SESSION_COOKIE_AGE` in settings).
- `DEBUG`, `SECRET_KEY`, `ALLOWED_HOSTS`, `CSRF_TRUSTED_ORIGINS`, the cookie security flags and `SECURE_SSL_REDIRECT` all come from the environment. Defaults must be safe for production, and local development overrides them in `.env`. With `DEBUG` off the app refuses to start with a weak `SECRET_KEY`. Django trusts nginx's `X-Forwarded-Proto` header, so Gunicorn must never be reachable except through nginx (not yet enforced, see `ROADMAP.md`). `config/tests.py` runs `check --deploy` with production values and starts Gunicorn once to check pages, the HTTPS header and static files.
- Mobile first: design for a 390 px wide phone, one-handed use, tap targets of at least 48 px, number inputs with `inputmode="decimal"` for weight and `inputmode="numeric"` for reps.
- Starting a session: the athlete picks a plan (club or their own), which preloads its active exercises in plan order, or "free", which starts empty. Exercises from any plan can be added and the order swapped. Finishing removes preloaded exercises that have no sets and are not ticked. `check` exercises get a tick, never sets. The logic lives in `training/services.py`.
- A session's date is prefilled with today and can be set to a past date (never a future one) to log a session already done.
- Each athlete has at most one open session (enforced by a database constraint). An open session finishes itself 26 hours after it was started, with its end time recorded as start + 3 hours; with no background job, this happens on the athlete's next visit (`get_open_session`). A session with nothing logged is discarded when it finishes.
- Logging flow: after each saved set, show the form again prefilled. Exercises with a Methode are prefilled with the suggestion from `training/methode.py` (calculated from the logged sets, nothing stored); for Methode 1 the athlete enters the working set first and the two warm-ups are logged with it (the first time an exercise is logged, the athlete logs the warm-ups too). Exercises without a Methode repeat the previous set's weight and reps.
- Keep the UI simple. A boring page that works beats a clever one.

## Methode

Most exercises are Methode 1 or Methode 2; some (e.g. Planks, Abs) have none. The Methode defines the training plan logic: how many reps per set the athlete must reach and how the weight changes across sets and sessions. The rules are written down in `docs/METHODE_RULES.md`; the app suggests targets and weights from them (Milestone 1.2). Deload weeks: the athlete marks the whole session at the start (only for a plan done before as a normal session); Methode 1 gets lighter suggestions, Methode 2 a hint, and deload sessions never count for later suggestions. Details in `docs/METHODE_RULES.md`.

## UI language

English for all UI text, code, comments and commits. Exception: the legal notice and privacy pages (`templates/legal/`) are in German.

## Open questions (ask the owner, do not guess)

1. Deload weeks for Methode 2: whether the app should suggest the −30 % weights (today only a hint), and whether deload weeks should be counted automatically. Milestone 2.3.
2. Whether `/api/sessions/<id>/` also returns a running session (marked open). Decide when planning phase 4 of Milestone 2.2.
