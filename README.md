# NetPulse Capstone: Hands-on 1–8

This local workspace contains two independent applications, as required by the
labs. `fastapi-react/` builds on Hands-on 1–7; `django/` is the separate
Hands-on 8 implementation. They do not share databases.

All eight numbered NetPulse PDFs were available in the source repository.
Hands-on 7 mentions separate supporting prompt text files; those files were not
found in the repository tree. The full three prompts are included in the PDF.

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

## FastAPI and React (Hands-on 1–7)

In the first terminal:

```bash
cd ~/Desktop/NetPulse-Capstone
source .venv/bin/activate
cd fastapi-react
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
This workspace is for local learning, not production deployment: the
FastAPI service has no authentication and Django uses development settings.
Bind both only to localhost.
