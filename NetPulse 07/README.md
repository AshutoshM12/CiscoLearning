# NetPulse Capstone Hands-on 7

Hands-on 7 extends the SQLite-backed NetPulse API with read-only device and alert analytics. The React dashboard fetches inventory and analytics from FastAPI; neither is hardcoded.

## Run

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
uvicorn app.main:app --reload
```

Open http://127.0.0.1:8000/docs. Run tests with `python -m pytest -q` from the project root. The SQLite database is stored as `netpulse.db` and ignored by Git. Structured JSON logging and request tracing from Hands-on 4 remain enabled.

Run the isolated CRUD demonstration with `python -m examples.sqlite_crud_demo`. It creates a temporary database and never deletes or changes the application database.

## Seed and dashboard

From the project root, run `python scripts/seed_devices.py` twice. The first run inserts missing demo rows; later runs skip existing rows by ID, name, or IP without overwriting them.

Run the API with `python -m uvicorn app.main:app --reload`. In a second terminal run `cd frontend`, `npm install`, and `npm run dev`, then open the Vite URL (usually http://localhost:5173/). Vite proxies `/devices` to FastAPI on port 8000.

`GET /devices` supports optional `status`, `device_type`, `search`, `limit` (1-100), and `offset` (0 or greater). It returns the existing JSON list shape, sorted by device ID before pagination. With an offset and no limit, the default page size is 20; without limit and offset, all matches are returned.

## Analytics

`GET /analytics/devices` returns fleet totals, router/switch/server online and offline counts, total alerts, per-device alert counts (including zero-alert devices), repeated-alert devices, and each device's latest alert. SQLAlchemy uses aggregate `COUNT`/`CASE`, `GROUP BY`, a `LEFT OUTER JOIN`, an `INNER JOIN` with `HAVING`, and a `ROW_NUMBER` latest-alert subquery. The endpoint is read-only and handles empty databases.

Run the repeatable, reversible demonstration with `python -m scripts.seed_demo_alerts`. It backs up the database before its first write and inserts only two `[HANDS-ON-07-DEMO]` alerts for an existing device. Repeat runs do not duplicate them. Remove only those rows with `python -m scripts.seed_demo_alerts --cleanup`; existing learner alerts and device records are preserved.

Hands-on 7 evidence is separated under `evidence/hands-on-07/` by backend, frontend, alert demo, and final validation. The backup database is evidence only and must not be included in the source ZIP.

## Request tracing

Every request gets one `X-Request-ID`, either a validated client value or a generated UUID. The same `request_id` is bound to structured route, service, event, and completion logs and returned in the response header. `request_id` identifies one HTTP request; `device_id` identifies the device across requests.

Example request with a chosen ID:

```bash
curl -i http://127.0.0.1:8000/health -H 'X-Request-ID: lab-trace-401'
```

Application JSON records include `event`, `level`, `timestamp`, and `request_id` where a request context exists. INFO records mark successful registration/status/alert events; WARNING marks handled 404/409 domain errors; ERROR records unexpected exceptions with a stack trace and safe exception type. A `request_completed` event records method, route path, HTTP status, and duration in milliseconds. Uvicorn startup/access lines may remain plain text.

The logger masks exact sensitive field names `password`, `token`, `api_key`, `authorization`, and `secret` case-insensitively. Redaction is a last-resort safety net: never log whole request bodies, credentials, personal data, or nested sensitive structures. Device IDs used in logs are restricted to short alphanumeric, underscore, and hyphen values; other values are logged as `invalid`.

The dashboard displays total, online, and offline counts derived from the API response, plus a table of device IDs, names, types, addresses, and statuses. Refresh reloads the live list. Loading, empty, and request-error states are included.

## Architecture

NetPulse remains one deployable modular monolith. Routes handle HTTP; the service applies registration, summary, and status-transition rules; `SQLAlchemyDeviceRepository` implements the `DeviceRepository` Protocol; and the event hook creates an alert with a UTC timestamp. The SQLite engine and ORM mappings live in `app/db`, while commits and rollbacks are owned by the session dependency rather than the service or repository. Structured logs annotate this existing flow without changing the public endpoints.

FastAPI generates `/openapi.json` from route declarations and Pydantic models; Swagger UI renders it at `/docs`.

## Python runtime

Uvicorn is the ASGI server and FastAPI is the ASGI application. ASGI supports asynchronous endpoints such as the simulated probe. The probe route offloads its synchronous SQLAlchemy lookup to a worker thread before awaiting the simulation, so it does not block the event loop. The other SQLAlchemy-backed routes are synchronous `def` handlers, which FastAPI runs in its thread pool. This differs from the older synchronous WSGI request interface, which does not provide ASGI's native async request model.

SQLite records persist across application restarts. The local `netpulse.db` file is created in the project root and must not be submitted.