# NetPulse Django

Hands-on 8 is an independent Django implementation of the NetPulse device-monitoring scenario. It does not import the FastAPI/React source or any earlier NetPulse database. Django uses its own `db.sqlite3` at this project root.

## Setup

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python manage.py check
python manage.py migrate
python manage.py runserver 127.0.0.1:8085
```

Windows PowerShell activation: `.venv\Scripts\Activate.ps1`. Open the dashboard at `http://127.0.0.1:8085/`, inventory at `/devices/`, and Django Admin at `/admin/`.

Create an administrator interactively with `python manage.py createsuperuser`; do not put credentials in source files or commit them. The Device model is registered for Admin CRUD, search by device ID/name/IP, type/status filters, and device-ID ordering.

## Model and Migrations

The `devices` Django app defines `Device` with a unique device ID, name, Router/Switch/Server type, generic IP address, Online/Offline status, location, and auto-created timestamp.

```bash
python manage.py makemigrations devices
python manage.py migrate
python manage.py makemigrations --check --dry-run
python manage.py showmigrations devices
python manage.py test devices
```

## Dashboard and MTV

The dashboard derives total, online, offline, and distinct-location counts from the ORM. Inventory search covers device name, ID, IP address, and location; type and status filters can be combined. Filtering is read-only and runs on the server. Add Device links to Django Admin.

MTV request flow: browser request -> URL pattern -> view -> Device model/ORM -> SQLite -> Django template -> browser response. Django templates inherit from `base.html` and handle loops, conditionals, empty states, and selected filters.

## Sample Data and ORM

Run `python manage.py seed_devices` twice to insert the 15 sample devices once. `get_or_create(device_id=..., defaults=...)` preserves matching learner records and never updates or deletes existing records. On a fresh database the sample gives 15 devices: 5 per type, 11 online, 4 offline, and 5 locations. Additional learner records remain and change live dashboard totals.

ORM examples:

```python
Device.objects.all()
Device.objects.count()
Device.objects.filter(status="Online")
Device.objects.filter(device_type="Router")
Device.objects.filter(location="Chennai")
Device.objects.filter(device_name__icontains="server")
```

These QuerySets map to SQL `SELECT`, `COUNT`, `WHERE`, and case-insensitive `LIKE` operations; evaluation occurs when the QuerySet is consumed.

## Evidence

Hands-on 8 evidence is separated under `evidence/hands-on-08/` into dashboard/inventory, seed data, and final validation. The Admin feature remains available at `/admin/`; its empty evidence folder was removed. See the [evidence index](evidence/hands-on-08/README.md) for the exact artifact list. The local database, virtual environment, and any interactive administrator credentials are not source artifacts.