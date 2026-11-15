#!/usr/bin/env bash
# Update the server: back up the database, pull, install, migrate, collectstatic,
# check, restart and test that the app answers. Stops at the first error.
#
# Run as the app user (trainer):   ~/BRC-fitness-app/deploy/deploy.sh [--now]
#   --now   run every step even without new commits (e.g. the first run after
#           this script itself arrived with a manual git pull)
#
# Optional settings (environment):
#   BACKUP_DIR    where pre-deploy backups go (default ~/backups)
#   KEEP_BACKUPS  how many pre-deploy backups to keep (default 2)
#   SERVICE       systemd service of the app (default brc-training)
#   SMOKE_URL     page that must answer 200 after the restart
#                 (default http://127.0.0.1:8000/login/; change it if GUNICORN_BIND moves)
set -eEuo pipefail

APP_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
PYTHON="$APP_DIR/venv/bin/python"
BACKUP_DIR="${BACKUP_DIR:-$HOME/backups}"
KEEP_BACKUPS="${KEEP_BACKUPS:-2}"
SERVICE="${SERVICE:-brc-training}"
SMOKE_URL="${SMOKE_URL:-http://127.0.0.1:8000/login/}"

step() { printf '\n==> %s\n' "$*"; }
fail() { printf '\nDEPLOY FAILED: %s\n' "$*" >&2; exit 1; }

now=false
case "${1:-}" in
  --now) now=true ;;
  "") ;;
  *) fail "unknown option '$1' (the only option is --now)" ;;
esac

cd "$APP_DIR"
[ -x "$PYTHON" ] || fail "no virtualenv at $PYTHON"

step "Checking for changes made directly on the server"
if [ -n "$(git status --porcelain --untracked-files=no)" ]; then
  git status --short --untracked-files=no
  fail "these files were changed on the server. Make the change in the repo instead, or undo it with: git checkout -- <file>"
fi

step "Looking for updates"
git fetch --quiet origin
branch="$(git rev-parse --abbrev-ref HEAD)"
old="$(git rev-parse HEAD)"
new_commits="$(git log --oneline "HEAD..origin/$branch")"
if [ -z "$new_commits" ] && ! $now; then
  echo "Already up to date: $(git log -1 --oneline). Nothing to do."
  exit 0
fi
echo "${new_commits:-No new commits; running every step anyway (--now).}"

# Where the database lives and which host name the app answers to, from the server's .env.
settings="$("$PYTHON" manage.py shell -c "from django.conf import settings as s; print(s.DATABASES['default']['NAME']); print((s.ALLOWED_HOSTS or [''])[0])" | tail -n 2)"
db_path="$(sed -n 1p <<<"$settings")"
host="$(sed -n 2p <<<"$settings")"
[ -n "$host" ] || fail "ALLOWED_HOSTS is empty in .env"
# If the service got DATABASE_PATH from somewhere else than .env, this script would
# look at the wrong file: stop before creating or migrating an empty database.
[ -f "$db_path" ] || fail "no database at $db_path. Is DATABASE_PATH in .env the one the service uses? Check: systemctl cat $SERVICE"

step "Backing up the database ($db_path)"
# The new backup is written and checked first; only then are older ones deleted.
backup="$BACKUP_DIR/db-$(date +%Y-%m-%d-%H%M%S)-pre-deploy.sqlite3"
"$PYTHON" manage.py backup_db "$backup"
ls -1t "$BACKUP_DIR"/db-*-pre-deploy.sqlite3 | tail -n +"$((KEEP_BACKUPS + 1))" | xargs -r rm --

# From here on the code changes: on any error, say how to go back.
how_to_go_back() {
  cat >&2 <<EOF

DEPLOY FAILED after the update started. The app may be on the new code or stopped.
Code before this deploy: ${old:0:7}. Database before this deploy: $backup

To go back to the old code:
  cd $APP_DIR && git reset --hard $old
  venv/bin/pip install -r requirements.txt
  venv/bin/python manage.py collectstatic --noinput
  sudo systemctl restart $SERVICE

Only if a migration ran and the data is wrong, also restore the database (app stopped):
  sudo systemctl stop $SERVICE
  cp "$backup" "$db_path" && rm -f "$db_path-wal" "$db_path-shm"
  sudo systemctl start $SERVICE
EOF
}
trap how_to_go_back ERR

step "Pulling"
git pull --ff-only --quiet origin "$branch"
echo "Now at $(git log -1 --oneline)"

step "Installing requirements"
"$APP_DIR/venv/bin/pip" install --quiet -r requirements.txt

step "Migrating the database"
"$PYTHON" manage.py migrate --noinput

step "Collecting static files"
"$PYTHON" manage.py collectstatic --noinput -v 0

step "Checking the settings"
"$PYTHON" manage.py check --deploy --fail-level ERROR

step "Restarting $SERVICE (asks for your password)"
sudo systemctl restart "$SERVICE"

step "Testing that the app answers ($SMOKE_URL)"
# nginx normally sends these headers; without them Django would redirect to HTTPS.
"$PYTHON" - "$SMOKE_URL" "$host" <<'EOF'
import sys
import time
import urllib.error
import urllib.request

url, host = sys.argv[1], sys.argv[2]
request = urllib.request.Request(url, headers={"Host": host, "X-Forwarded-Proto": "https"})
for attempt in range(15):
    try:
        with urllib.request.urlopen(request, timeout=5) as response:
            print(f"{response.status} OK")
            sys.exit(0)
    except urllib.error.HTTPError as error:
        sys.exit(f"The app answered {error.code} instead of 200.")
    except OSError:
        time.sleep(1)
sys.exit("The app did not answer within 15 seconds.")
EOF

trap - ERR
step "Service status"
systemctl status --no-pager --lines=5 "$SERVICE" || true

printf '\nDeploy done: %s -> %s\n' "${old:0:7}" "$(git rev-parse --short HEAD)"
