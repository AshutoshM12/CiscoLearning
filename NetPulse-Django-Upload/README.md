# NetPulse Django

An independent Django implementation of the NetPulse device-monitoring scenario. It uses Django ORM, a local SQLite database, Django Admin, server-rendered templates, and plain CSS. It does not import the earlier FastAPI/React application or its database.

## Requirements and setup

Python 3.10 or newer is recommended.

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python manage.py migrate
python manage.py check
python manage.py test
```

Windows PowerShell activation:

```powershell
py -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python manage.py migrate
```

`db.sqlite3` is created locally and ignored by Git. The `.gitignore` also excludes Python caches, `.venv`, environment files, and `node_modules`; it applies only to this standalone project and does not change any other workspace.

## Run the application

```bash
python manage.py runserver 127.0.0.1:8085
```

- Dashboard: <http://127.0.0.1:8085/>
- Device inventory and filters: <http://127.0.0.1:8085/devices/>
- Django Admin: <http://127.0.0.1:8085/admin/>

Create your own admin account interactively with `python manage.py createsuperuser`. Do not commit credentials. The Add Device button opens Django Admin's device creation form and requires an authenticated admin user.

For production, set `DJANGO_SECRET_KEY` to a secret value, set `DJANGO_DEBUG=false`, and configure `DJANGO_ALLOWED_HOSTS` as a comma-separated host list. The checked-in default key is only for local development.

## Model, migrations, and Admin

`Device` contains a unique device ID, name, type (Router/Switch/Server), IP address, status (Online/Offline, default Online), location, and creation timestamp. Django Admin supports listing, searching by ID/name/IP, filtering by type/status, and ordering by device ID.

Useful migration commands:

```bash
python manage.py makemigrations
python manage.py migrate
python manage.py makemigrations --check --dry-run
python manage.py showmigrations devices
```

## Dashboard and MTV flow

The dashboard derives total devices, online/offline totals, and distinct locations from ORM queries. Inventory filters are read-only GET parameters: `q` searches name, ID, IP, and location; `device_type` and `status` narrow results. The Clear link removes all filters.

The request flow is **browser → URL route → view → model/ORM → SQLite → template → browser**. Django ORM expressions such as `Device.objects.filter(status="Online")` are translated to SQL by Django and executed against the configured database.

## Seed data

```bash
python manage.py seed_devices
python manage.py seed_devices
```

The command uses `get_or_create(device_id=..., defaults=...)` for 15 predefined devices (5 routers, 5 switches, 5 servers). It never overwrites or deletes records. It reports created, existing, and current total counts. On a fresh database the dashboard shows 15 total, 11 online, 4 offline, and 5 locations; existing records remain and affect those totals. The second run creates zero additional records.

Explore ORM queries in the Django shell:

```python
from devices.models import Device
Device.objects.all()
Device.objects.count()
Device.objects.filter(status="Online")
Device.objects.filter(device_type="Router")
Device.objects.filter(location="Chennai")
Device.objects.filter(device_name__icontains="server")
```

## Verification and evidence checklist

Run `python manage.py check` and `python manage.py test`. Tests use Django's isolated test database and do not modify the local learner database.

For a capstone submission, capture:

- Admin Devices page showing list, search/filter, and Add/Change actions.
- Dashboard with 15 / 11 / 4 / 5 totals on an otherwise empty local database.
- Inventory search and type/status-filter examples, plus the Add Device form.
- First and second `seed_devices` outputs and passing test results.
