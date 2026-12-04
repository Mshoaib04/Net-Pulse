# NetPulse Capstone

## Hands-on folders

The numbered folders organize the work by lab, alongside the original
`fastapi-react/` and `django/` applications:

| Folder | Lab |
| --- | --- |
| [Handson_1](Handson_1/) | Network monitoring architecture |
| [Handson_2](Handson_2/) | Python backend fundamentals |
| [Handson_3](Handson_3/) | Database integration and Python runtime |
| [Handson_4](Handson_4/) | Structured logging and request tracing |
| [Handson_5](Handson_5/) | Backend and frontend |
| [Handson_6](Handson_6/) | Backend and frontend |
| [Handson_7](Handson_7/) | Advanced SQLite |
| [Handson_8](Handson_8/) | Django |
| [Handson_9](Handson_9/) | Authentication and secure coding |

Hands-on 1–7 contain copies of the cumulative **pre-security** FastAPI/React
application, not historical snapshots from the end of each lab. Hands-on 8 is
the separate Django application. Hands-on 9 contains a copy of the secured
`fastapi-react/` application. Copies do not update each other automatically.
See [Hands-on 9 evidence](Handson_9/screenshots/) and the earlier
[screenshots](screenshots/).


## Setup on macOS

From this directory:

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r fastapi-react/requirements.txt -r django/requirements.txt
cd fastapi-react/frontend
npm install
cd ../..
```

## Hands-on 1–7 pre-security copies

The numbered copies are unauthenticated learning snapshots. To run one,
substitute its folder for `Handson_7` below:

```bash
cd Handson_7
../.venv/bin/python scripts/seed_devices.py
../.venv/bin/python -m uvicorn app.main:app --host 127.0.0.1 --port 8010
```

In another terminal, run `cd Handson_7/frontend && npm install && npm run dev -- --port 5174 --strictPort`.
These commands use that copy's own database. Do not expose the API publicly.

## FastAPI and React (Hands-on 9)

Before the first run, back up an existing `fastapi-react/netpulse.db` using
SQLite's backup command, for example from `fastapi-react/`:

```bash
test ! -e netpulse-pre-handson9.db && sqlite3 netpulse.db ".backup netpulse-pre-handson9.db"
```

Only run the backup when `netpulse.db` already exists. Then copy
`fastapi-react/.env.example` to
`fastapi-react/.env` and set your own random `JWT_SECRET_KEY` (at least 32
bytes) and two different `DEMO_ADMIN_PASSWORD` and `DEMO_VIEWER_PASSWORD`
values (at least 12 characters each). Keep `.env` private and never commit it.
If the signing key is omitted, a random process-local key is generated and
tokens stop working after restart.

In the first terminal:

```bash
cd ~/Desktop/NetPulse-Capstone
source .venv/bin/activate
cd fastapi-react
python -m scripts.seed_users
python scripts/seed_devices.py
python scripts/demo_alerts.py
python -m uvicorn app.main:app --host 127.0.0.1 --port 8010
```

In a second terminal:

```bash
cd ~/Desktop/NetPulse-Capstone/fastapi-react/frontend
npm run dev -- --port 5174 --strictPort
```

Dashboard: http://127.0.0.1:5174/; API documentation:
http://127.0.0.1:8010/docs. These ports avoid the existing Product API and
employee UI on ports 8000 and 5173. The Vite proxy is for development; a
production host would need its own same-origin reverse proxy.
Sign in as `admin` or `viewer` with the password configured locally. The
user seed is idempotent and does not change existing accounts or passwords.
Both roles can read devices and alerts; only admin can create devices or
change status. Refreshing or logging out clears the in-memory session.
The [security assessment](fastapi-react/SECURITY_ASSESSMENT.md) explains the
controls and remaining production limitations.

The device seed is repeatable and never overwrites existing records. The alert
seed creates four clearly marked records, including two on one device. Each
execution first creates a timestamped SQLite backup. To remove *only* these
marked alerts, run `python scripts/demo_alerts.py --cleanup` from
`fastapi-react/`. Backups and databases stay local.

```bash
cd ~/Desktop/NetPulse-Capstone/fastapi-react
../.venv/bin/python -m pytest -q
../.venv/bin/python -m examples.async_probe_demo
../.venv/bin/python -m examples.sqlite_crud_demo
cd frontend && npm run build
```

The device check is simulated; the app does not contact network devices.
The backend is a layered modular monolith: routes call services, services use a
repository, and the event hook creates alerts for online-to-offline
transitions. SQLite and the alert are committed atomically. Uvicorn is an ASGI
server for FastAPI, enabling asynchronous requests; the older WSGI interface is
synchronous. Request IDs correlate safe JSON events, not devices over time.
The analytics use grouped SQL queries, an outer join for devices without
alerts, an inner join and HAVING for repeated alerts, and a latest-alert
subquery. SQLite's query plan scans the small alerts table and uses temporary
sorting/grouping structures; no index was added for this small teaching dataset.

## Django (Hands-on 8)

In another terminal:

```bash
cd ~/Desktop/NetPulse-Capstone
source .venv/bin/activate
cd django
python manage.py migrate
python manage.py seed_devices
python manage.py createsuperuser
python manage.py runserver 127.0.0.1:8085
```

Dashboard: http://127.0.0.1:8085/; inventory: `/devices/`; Admin: `/admin/`.
Create your own admin credentials interactively; none are supplied. Without
`NETPULSE_DJANGO_SECRET` a random development key is generated on each server
start, so admin sessions end after a restart. For persistent sessions, set a
private random value in that environment variable before starting the server.
Never commit it. The seed preserves existing devices and, in an empty
database, yields 15 devices, 11 online, 4 offline, and 5 locations.

```bash
python manage.py check
python manage.py makemigrations --check --dry-run
python manage.py test
```

Django follows browser → URL → view → ORM/model → SQLite → template → browser.
This workspace is for local learning, not production deployment. Local HTTP
does not protect passwords or tokens in transit, and Django uses development
settings. Bind both only to localhost.
