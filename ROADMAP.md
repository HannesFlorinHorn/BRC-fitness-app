# Roadmap

Last updated: 2026-12-30. Current milestone: **2.2**.

Goal: the training season has already started, so the first priority is a small, reliable app that collects data. Everything fancy comes later.

How to use this file: work on the current milestone only, tick items off when done, and record changes of direction in the decisions log at the bottom.

## Milestone 1.1: build the core app (local)

Goal: login, record a session, review history, running on the owner's machine.

- [x] Create the repo, Django project (`config/`) and app (`training/`), `requirements.txt`, `.env.example`, `.gitignore` (including `.env`, `db.sqlite3`, backups)
- [x] Models and migrations: custom User (email login), Category, Exercise (with method 1/2, active flag), Plan + PlanExercise, Session, SessionExercise, ExerciseSet (UUID keys)
- [x] Admin: all models registered, exercise catalog editable, sessions viewable by staff
- [x] Seed data: categories (legs, arms, core), club plans (Legs, Arms, Core) and the real exercise list with each exercise's Methode and plan order (ask the owner for the list)
- [x] Login and logout pages, login required for everything else
- [x] Pages: start session from a plan (preloads its exercises) or free, add exercise from catalog, swap exercise order, add sets (prefilled from the previous set), tick "check" exercises as done, delete last set, finish (skipped exercises are dropped)
- [x] Pages: history list and session detail (own data only)
- [x] Design tokens from `docs/design/DESIGN.md` applied via `custom.css` on top of Pico.css
- [x] Tests: permission test (athlete A vs B), a model test, and one test of the full logging flow

Done when: a full session can be recorded and found again in the history, and the permission test passes.

## Milestone 1.2: run locally, test and debug

Goal: find the problems on your own machine before any server exists.

- [x] Run from a clean clone using only the commands in `CLAUDE.md`
- [x] Create 2-3 test athletes and one coach in the admin; log several realistic sessions
- [x] Open the app on a real phone over the local network (`runserver 0.0.0.0:8000`, add your computer's LAN address to `ALLOWED_HOSTS`) in Safari and Chrome; fix layout and usability problems
- [x] Check login persistence on the phone (session stays valid across days; cookie lifetime set deliberately)
- [x] Confirm test accounts cannot see each other's data by trying direct URLs
- [x] Back up with `sqlite3 ... ".backup"`, delete the database, restore from the backup and check that the data is back
- [x] Legal pages and texts: legal notice (`/legal/`) and privacy notice (`/privacy/`) in German, readable without login, linked only from the login page (link labels in English). Drafted without legal advice; have them checked before go-live.
- [x] Consider dropping Pico.css (keeping only `custom.css`) if overriding its styles keeps causing trouble during phone testing. No trouble found; Pico stays.
- [x] Methode 1 and 2: suggest weights and target reps on the sets page, following `docs/METHODE_RULES.md` (pulled forward from Milestone 2; deload weeks stay in Milestone 2)
- [x] Short bug list written down and cleared

Bug list:

- [x] Email login is case-sensitive: `Anna@club.de` and `anna@club.de` count as different accounts. Until fixed, create accounts in lowercase.
- [x] Session lifetimes: staff accounts are logged out after 30 minutes without activity, athletes after 7 days. Every request restarts the timer (`accounts/session_lifetime.py`).
- [x] Auto-finish rule change: an open session closes automatically after 26 hours instead of 4. When auto-closed, its end time is stored as start + 3 hours. Update `CLAUDE.md` and the tests with it.
- [x] Friendly error pages: styled `404.html`, `403.html`, `403_csrf.html` (expired form) and `500.html` with a way back to the history. Opening the address of an action (finish, tick, move, delete last set) goes back to the session log instead of an empty 405 page; opening `/logout/` goes back to the history without logging out.
- [x] Each exercise at most once per session. The exercise picker lists only exercises not yet in the session, and adding checks it again on the server (a stale page or double tap must not create a duplicate). To decide when planning: a database rule as well, and what happens when a plan contains the same exercise twice.
- [x] Adding an exercise always redirects to the session log (today, weight exercises go straight to their sets page).
- [x] History lists sessions newest first. The list was unsorted because Django drops the default ordering in queries that count; it now sorts by training date, then by logging time.
- [x] Session notes got lost: notes typed on the session log were only saved by Finish, so opening an exercise or "Add exercise" first threw them away. The notes field is hidden for now; it comes back in Milestone 2.

Done when: you have logged real-looking sessions on your phone without surprises and a restore has worked.

## Milestone 1.3: go live for the group (done 2026-11-15)

Goal: colleagues can reach it over HTTPS and start logging.

- [x] Production settings from the environment: `DEBUG` off, strong `SECRET_KEY`, `ALLOWED_HOSTS`, `CSRF_TRUSTED_ORIGINS`, secure cookies, proxy header setting
- [x] Gunicorn (few workers; SQLite allows one writer at a time) and WhiteNoise for static files
- [x] Hosting: LXD container on a friend's NAS, Gunicorn as a systemd service (`brc-training`), the friend's nginx in front with HTTPS, DuckDNS domain, real database moved there from the laptop

Everything else from 1.3 moved to Milestone 2 (first block) on 2026-11-15.

## Milestone 2.1: secure the server and open up (done 2026-12-25)

Goal: the real data is safe on the server, and new people can find the app and register. Work in this order; registration and the landing page each get their own plan, agreed with the owner, before coding.

- [x] Deploy script `deploy/deploy.sh`: refuses local changes, backup with `backup_db` (last 2 in `~/backups`; stops if the database is missing or empty), fast-forward pull, install, migrate, collectstatic, check, restart, smoke test of the login page; prints how to go back on failure. Dry-run tested against a throwaway clone; the first real run is the 2.1 deploy
- [x] Privacy notice updated (2026-11-15): registration with the club code and consent checkbox, no access logs stored, hosting on a privately run server in Germany (host not named, no data processing agreement: owner's decision)
- [x] Have both legal texts checked before the invite link goes out. Ask the friend to confirm nginx keeps no access or error logs with IP addresses for this domain, or the privacy notice is wrong. Priority: high
- [x] Registration with the club code and invite link (`/register/?code=...`), consent checkbox, newest accounts first in the admin. Existing athletes are informed by the owner; the "how to log in" note was dropped (the invite link replaces it)
- [x] Landing page at `/` (history moved to `/history/`; logged-in athletes are sent there): sticky header with section links, Sign up (while registration is open) and Log in; a Features section with screenshots from a demo database (never real data) and an Install section with home screen steps for iPhone and Android; home screen icon from the club flag; `noindex` on every page
- [x] Deload week (urgent, inserted 2026-11-23 for KW 48): the athlete turns on "Deload week" when starting a session from a plan done before; Methode 1 suggests Sets 3+4 at the Set 2 weight × 5, Methode 2 shows the coach's rule as a hint; deload sessions never count for later suggestions; "Deload week" label in history, log and detail. Methode 2 is ticked done after 2 sets
- [x] Deploy 2.1 to the server (by the owner, at the end of the milestone). The script is not on the server yet, so the first time: `git pull` by hand (it does not touch the database), then `./deploy/deploy.sh --now`, which backs up before migrating. Then check that registration is closed, then set `REGISTRATION_CODE` (three words with hyphens), restart and register once with a test account via the invite link. Send the link around only after the legal check
- [x] Retire `run_training.sh` on the laptop (it would start a second, diverging copy of the data)

Done when: updates run through the deploy script, and a new person can register under the agreed rules after accepting the updated privacy notice. (The off-server backup moved to 2.2 on 2026-12-25.)

Moved to Milestone 2.2 on 2026-12-25: nightly off-server backup with `clearsessions`, the deload suggestion fix, server setup in the repo.

## Milestone 2.2: React frontend

Goal: the training pages run as a React app at `/app/`, fed by a JSON API at `/api/` (Django REST Framework), without the full page reload after every saved set. The old Django pages keep working until phase 6, so athletes can always log. Each phase is planned in detail with the owner before coding, and ends with passing tests and a deploy, so the server never holds half-finished work. No new features until the switch is done (they would have to be built twice).

Stays Django: landing page, login, registration, legal pages, error pages, admin. The logic stays in Python (`training/methode.py`, `training/services.py`); React only shows data and sends it, it never calculates suggestions.

- [ ] Phase 1, read-only API: DRF settings (login only through the Django session cookie, 403 JSON instead of the login redirect, browsable API only with `DEBUG` on, `no-store` on answers), `GET /api/me/` (email, staff yes/no, open session; runs the 26-hour auto-finish), `GET /api/sessions/` (history), `GET /api/sessions/<id>/` (one session, finished or running, with `is_finished`; another athlete's id gives 404). API permission tests (athlete A vs B) in `training/test_api.py`
- [ ] Phase 2, frontend skeleton: React at `/app/`, using the Django login cookie and CSRF token, built into the static files, `deploy/deploy.sh` adjusted. To decide when planning: TypeScript, and where the frontend is built (laptop with the built files committed, or on the server with Node)
- [ ] Phase 3, history and session detail in React
- [ ] Phase 4, logging flow: write endpoints and React pages for start, session log, sets page (no reload after "Save set"), add exercise, tick, move, delete last set, finish. Staff stay read-only. Errors shown clearly, typed values kept on a bad connection.
- [ ] Phase 5, trial run: the owner and 1-2 athletes log with `/app/` while the old pages stay available
- [ ] Phase 6, switch over: the old training addresses forward to `/app/`; the old templates are removed after a few weeks without problems
- [ ] Nightly job on the server: SQLite backup copied off the server (off the NAS too), restore tested once, plus `python manage.py clearsessions` to delete expired logins. Where the copies go is still to be decided with the owner. Priority: low Owner's decision 2026-12-30: later in this milestone, not before phase 1

Done when: athletes log their sessions in the React app, the old training addresses forward to it, and the API permission tests (athlete A vs B) pass.

## Milestone 2.3: make it useful

- [ ] Only nginx may reach Gunicorn: `config/gunicorn.conf.py` still binds to `0.0.0.0:8000`. Make the address configurable (`GUNICORN_BIND`, default `127.0.0.1:8000`) and set up a firewall in the container (`ufw`): port 8000 only from nginx's address, SSH only from the VPN, everything else incoming blocked. The container has its own IP in the friend's home network, so today any device there can reach Gunicorn and SSH directly. Needed before the login limit in Milestone 3. When the bind address changes, set `SMOKE_URL` for `deploy/deploy.sh`
- [ ] Container hardening: SSH keys only, automatic security updates, journald size limit so logs cannot fill the disk
- [ ] Raise HSTS (`SECURE_HSTS_SECONDS`) from 1 hour to 1 year once HTTPS has run stably for a few weeks
- [ ] Progress charts: estimated 1RM per exercise, weekly volume, personal records
- [ ] Coach overview page (athletes, last session, consistency) instead of the admin
- [ ] Edit and delete sessions, exercise catalog page, CSV export
- [ ] Session notes field back in the athlete pages, without losing typed text (e.g. notes asked on a finish page, or autosaved). The backend still stores notes; only the field was removed in 1.2.
- [ ] Fix the suggestions for the deload week (plan with the owner first). Methode 2 today prefills the normal weight and target reps and still plans Set 3, so the athlete works out −30 % × 15 alone; the "No normal session for this exercise yet" hint exists only for Methode 1. Also to discuss: "different weights, plan kept" means an athlete who works up within a session (e.g. Split squats 10 / 15 / 17.5 kg × 15) never gets a raise. Priority: low
- [ ] Deload weeks, the rest: Methode 2 suggestions at −30 % (today only a hint), and whether the app should count deload weeks itself instead of the athlete's switch (the deload week itself is done in 2.1)
- [ ] "My plans" page: athletes create their own plans, add and reorder exercises (model exists since 1.1; until then plans are created in the admin)
- [ ] Feedback field (details to be agreed with the owner)
- [ ] Session log shows which exercises are still open vs done. Decide when a weight exercise counts as done (first set, marked by the athlete, or target sets reached once the Methode rules exist) and how strong the highlight is (a red border on every open card was too much).
- [ ] Forgotten password: at least a hint on the login page whom to contact (the owner resets it in the admin); reset by email only later, it needs an email provider
- [ ] Server setup in the repo: copy of the systemd service file and a short `docs/SERVER.md` (no secrets, no domain), so the container can be rebuilt or moved to the Pi. Priority: low
- [ ] Notice when something fails: alert when the nightly backup did not run, uptime check for the app (an outside service; ask first)

## Milestone 3: phone polish

- [ ] Limit failed login attempts (e.g. `django-axes`; new dependency, ask first; needs the visitor's real IP from nginx and the Gunicorn firewall from 2.3, or the limit can be bypassed)
- [ ] Two-factor login for staff accounts (to be planned with the owner)
- [ ] Move the admin away from the well-known `/admin/` address
- [ ] Better logging screens (steppers, rest timer, keep screen awake)
- [ ] Home Screen shortcut beyond 2.1 (instructions and `apple-touch-icon` exist): only if needed, a web app manifest (PWA install features, ask first)
- [ ] Draft of the running session kept locally and uploaded when online
- [ ] Only if needed: API layer (Django REST Framework) and a React frontend

## Milestone 4: Raspberry Pi

- [ ] Same setup as on the NAS (venv, systemd, Gunicorn) on a Pi with an SSD (not an SD card), Ethernet, Cloudflare Tunnel as the front door
- [ ] Move the SQLite file, check data, keep the NAS container for a week as fallback

## Milestone 5: extras

- [ ] Notifications, personal records history, further design polish, whatever the group asks for

## Decisions log

- 2026-11-04: Django with server-rendered pages for the first milestones. No API or JavaScript framework until Milestone 3 and only if needed.
- 2026-11-04: **SQLite instead of Postgres.** Tiny data volume, one file to back up and move to the Pi. Backups use `sqlite3 .backup`.
- 2026-11-04: Browser only, no installed app. Login uses Django's server-set session cookie, never a token in browser storage. Email + password, accounts created by the owner.
- 2026-11-04: Milestone 1 split into 1.1 build, 1.2 local testing, 1.3 live deployment.
- 2026-11-04: Design drafted in Google Stitch and handed over via `docs/design/DESIGN.md` plus screenshots.
- 2026-11-04: UI language is **English**.
- 2026-11-04: Custom user model with **email as login**, created before the first migration.
- 2026-11-04: **Methode is fixed per exercise** (`Exercise.method`, 1 or 2), not chosen per session. Milestone 1 only stores it; the plan logic it drives comes later.
- 2026-11-05: `SessionExercise.method` stores a snapshot of the exercise's Methode at logging time, so history stays correct if the coach changes an exercise's Methode.
- 2026-11-04: Sessions have no title. They are labelled by their categories.
- 2026-11-05: **Categories are the training plans** (fixed templates, editable by the coach in the admin). Starting a session from a plan preloads its active exercises in order; athletes may add exercises from other plans and swap the order. `Session.categories` was removed: a session's categories are derived from its exercises.
- 2026-11-05: **Plans are their own model**, replacing "categories are plans" from earlier the same day. Club plans have no owner and are edited by the coach in the admin; athletes can own private plans. An exercise can be in several plans. Category is only the muscle group again.
- 2026-11-05: Club plans seeded: Legs (Mon), Arms (Wed), Core (Fri), 14 exercises. **Methode is optional** (Planks, Abs have none). Exercises are tracked either as weight × reps or as **tick when done** (Planks, Abs). Variants (plank sides, shoulder directions) are one entry each; athletes know what to do.
- 2026-11-06: Session date is prefilled with today and may be changed to a past date, so a session already done can be logged.
- 2026-11-06: **One open session per athlete.** It finishes itself 4 hours after it was started, on the athlete's next visit. Sessions with nothing logged are discarded.
- 2026-11-06: The coach has **two accounts**: a normal athlete account to train with and a staff account to see everyone's data in the admin. Staff accounts cannot log sessions.
- 2026-11-06: In `DESIGN.md`, the color list at the top wins over the text below it (red `#ba0022`, light background). Pico.css and the fonts are stored in `static/`, so pages load nothing from Google or a CDN.
- 2026-11-06: An exercise's `tracking` never changes between sets and check once logged, so it is not copied per session like the Methode. Session labels stay derived from current categories and are not stored.
- 2026-11-08: An open session now finishes itself **26 hours** after it was started (was 4), so a session can be finished the next morning. The auto-finished end time is recorded as start + 3 hours.
- 2026-11-08: **Each exercise at most once per session**, enforced by a database rule. The picker hides exercises already in the session. A plan that lists an exercise twice loads it once, at its first position.
- 2026-11-08: The session notes field is removed from the session log until Milestone 2, because typed notes were lost when leaving the page before Finish.
- 2026-11-08: Landing page, registration, feedback field and the open/done highlight on the session log move from 1.2 to **Milestone 2**.
- 2026-11-09: **Login lifetime depends on the account, not the page** (admin and app share one cookie): staff accounts 30 minutes, athletes 7 days, both counted from the last request.
- 2026-11-09: Buttons that change data stay POST-only. Opening their address directly redirects to the session log; `/logout/` opened directly does not log out (so other websites cannot log anyone out).
- 2026-11-09: The app is a **private project of the owner**, not run by the club. Legal notice and privacy notice name the owner (c/o the club's address); legal basis is the athletes' consent; supervisory authority LDA Brandenburg. The links appear only on the login page. The two legal pages are in **German**; the rest of the UI stays English.
- 2026-11-09: **Methode rules written down** in `docs/METHODE_RULES.md`. The app suggests (never enforces): lower end of each range, 2.5 kg steps rounded down. The logic moves into Milestone 1.2; deload weeks stay in Milestone 2.
- 2026-11-09: **Methode 2 depends only on the last session.** Its plan of the day (target reps and weight) is stored with the first set. All sets at 15+ reps raise the weight at once; a set below 10 reps lowers the target one step (at 10: −2.5 kg); a lighter set means the plan is repeated.
- 2026-11-09: **Methode 2 rules refined** (see `docs/METHODE_RULES.md`): the first session sets the starting weight (highest weight with 10+ reps, target 10); targets can be skipped; all sets below 10 reps lower the weight and set target 15; different weights within a session keep the plan. Uncovered cases keep the plan, and a failing calculation falls back to repeating the last set.
- 2026-11-09: **Methode exercises tick themselves done** after Set 4 (Methode 1) or Set 3 (Methode 2) and are greyed out in the session log. Sessions logged before this stay unticked.
- 2026-11-09: **Milestone 1.2 done**: tested locally and on the phone, clean clone and backup/restore checked. Current milestone is now 1.3 (go live).
- 2026-11-09: **Production settings**: HTTPS redirect and proxy header (Caddy in front, Gunicorn never exposed), HSTS starting at 1 hour without subdomains or preload, and the app refuses to start with a weak secret key when DEBUG is off.
- 2026-11-09: **SQLite and logging for production**: `DATABASE_PATH` from the environment, WAL mode with a 5 s busy timeout and immediate transactions for several Gunicorn workers (write safety stays strict), `STATIC_ROOT` for collectstatic, warnings and errors logged to the console without 404s.
- 2026-11-13: **WhiteNoise** (6.12.0) serves static files with fingerprinted, compressed names cached for a year. With DEBUG off, `collectstatic` must run before every start (tests use Django's plain storage instead).
- 2026-11-13: **Gunicorn** 26.2.0 (27 was only days old): 2 workers, 30 s timeout, workers recycled after about 1000 requests, no access log (Caddy logs requests). `forwarded_allow_ips` stays at its default, because Django reads `X-Forwarded-Proto` itself; a test proves HTTPS detection works even when Gunicorn does not trust the proxy.
- 2026-11-14: **Hosting on a friend's NAS** instead of a VPS: an LXD container running Gunicorn as a systemd service, the friend's existing nginx in front (it handles HTTPS), a DuckDNS domain. Replaces Caddy and Docker Compose (the friend prefers no Docker). Entries above that mention Caddy now mean nginx.
- 2026-11-15: **Milestone 1.3 done**: the app is live with the real database. The open 1.3 tasks (backups off the server, Gunicorn reachable only from nginx, hardening, login limits, legal texts, colleague accounts) moved to the top of Milestone 2. Current milestone is now 2.
- 2026-11-15: **Milestone 2 split into 2.1 and 2.2.** 2.1 secures the server (Gunicorn only via nginx, off-server backups, deploy script, server setup in the repo), updates the legal texts and adds registration and a landing page; everything else goes to 2.2. Login limits, two-factor login for staff and moving the admin go to Milestone 3. Dropped: "more tests" as its own task (the permission-test rule in `CLAUDE.md` stays) and an account deletion feature (deletion requests are handled by the owner, as the privacy notice will say). Current milestone is now 2.1.
- 2026-11-15: **Gunicorn firewall moved from 2.1 to 2.2.** The direct way to Gunicorn is open only inside the friend's home network (the container has its own IP there, reached by the owner via VPN + SSH), not from the internet, and login plus permissions still apply on it. The off-server backup protects against the likelier loss and comes first.
- 2026-11-15: **Registration with a club code**, no owner approval: `REGISTRATION_CODE` in the server's `.env` (empty = closed, 12+ characters with DEBUG off), invite link `/register/?code=...` fills it in. New accounts are active at once and listed first in the admin. Consent is a required checkbox and is not stored in the database (the join date shows when it was given); existing athletes are informed by the owner.
- 2026-11-15: **Privacy notice without naming the host** and without a data processing agreement (owner's decision). It states that no access logs are stored; this must stay true for the friend's nginx.
- 2026-11-15: **Landing page at `/`**, the history moves to `/history/`. One scrolling page with Features and Install sections, linked from a sticky header (plain anchor links, no JavaScript). Screenshots come from a throwaway demo database with a made-up athlete, never from real data. Every page carries `noindex`: the app is for a closed group.
- 2026-11-15: **Home screen icon allowed** (`apple-touch-icon`, 180 px opaque PNG of the flag) together with written install steps. Not a PWA: no manifest and no service worker, which stay out of scope.
- 2026-11-15: **Deploy script** `deploy/deploy.sh` replaces the manual update steps. Backups use a `backup_db` command (SQLite's backup function through Django's connection, checked with `integrity_check`), so the server needs no `sqlite3` program and the nightly backup can reuse it. No automatic rollback: on failure the script prints the old commit and the backup path.
- 2026-11-05: The athlete page for building own plans moves to **Milestone 2**. Until then, plans are created in the admin.
- 2026-11-23: **Deload week pulled into 2.1** (KW 48 is a deload week). The athlete marks the whole session with a switch at the start (Pico's switch, no JavaScript); only for a plan with at least one exercise logged in a normal session, never for a free session. Methode 1: warm-ups from the normal working weight, Sets 3+4 at the Set 2 weight (75 %) × 5, Set 5 optional. Methode 2 keeps its suggestions and shows the coach's rule as a hint. Deload sessions are left out of every later suggestion. **Methode 2 is now done after 2 sets** in every session (simpler, and a deload has one set fewer).
- 2026-12-25: **Milestone 2.1 done** (deploy and legal check confirmed by the owner). Moved to 2.2: the nightly off-server backup, combined with `clearsessions` into one task (priority high); the deload suggestion fix (now low priority); server setup in the repo. Current milestone is now 2.2.
- 2026-12-30: **React frontend as the new Milestone 2.2** (owner's decision), replacing the plan of a small plain-JS file for the sets page. The old Django pages stay until the switch is done; landing page, login, registration, legal pages, error pages and admin stay Django. API with Django REST Framework 3.18.3 (without the optional `django-filter` and `Markdown`), login only through the Django session cookie. The former 2.2 ("make it useful") becomes **2.3**; the nightly backup stays in 2.2, after phase 1.
- 2026-12-30: **The API has two login locks**: `accounts/login_required.py` (Django's login middleware, answering 403 JSON for `/api/` instead of redirecting) and DRF's `IsAuthenticated`. DRF marks all its views as exempt from Django's login middleware, so the middleware ignores that mark for API addresses. Tests check each lock on its own and every API address.
- Open: Methode 2 deload weights and automatic counting of deload weeks (Milestone 2.3).
- 2026-12-30: **The session detail endpoint returns running sessions too** (owner's decision, was open for phase 4), marked with `is_finished: false`; the 26-hour rule runs first. Weights are sent as JSON numbers (`62.5`), not as text. The detail page still redirects a running session to the session log.
