# NetPulse - Hands-on 6

NetPulse is a FastAPI + SQLite device inventory API with a React + TypeScript dashboard.
This folder continues the Hands-on 5 application from `Netscape1`, with a separate
copy of its SQLite records. The original project is unchanged.

## Backend

From the project root:

```bash
cd /home/ashutom3615/Desktop/Netscape2
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements-dev.txt
python scripts/seed_devices.py
python -m pytest -q
python -m uvicorn app.main:app --reload --port 8001
```

The API is available at `http://127.0.0.1:8001/devices` and Swagger at
`http://127.0.0.1:8001/docs`. Run backend commands from this project root so the
default SQLite URL opens this folder's `netpulse.db`.
The seed script is safe to run repeatedly. It adds
the 15 demo devices without changing existing records.

## Dashboard

In another terminal, from this project root:

```bash
cd frontend
npm ci
npm run build
npm run dev
```

Open `http://localhost:5174`. The Vite development proxy forwards `/devices` to
FastAPI on port 8001. These ports keep this copy separate from the Hands-on 5
servers on ports 5173/8000. Both servers must be running; `npm run build` only
checks and generates the production assets, not an API server.

## Device registration

`POST /devices` requires:

- `name`: a nonblank string, trimmed, with at most 120 characters.
- `device_type`: `router`, `switch`, or `server`.
- `ip_address`: a valid IPv4 or IPv6 address.

`status` is optional and defaults to `online`; `offline` is also supported by the
API. The registration form uses the default online status. IDs are generated as
UUID strings; the form does not ask users to supply IDs.

Successful requests return HTTP 201 and the saved record. Invalid inputs return
422 with validation details; a duplicate name or IP returns 409 with a useful
message. Existing rows are never overwritten.

## Search and filtering

The dashboard combines the existing `GET /devices` parameters:

```text
/devices?search=Chennai
/devices?status=offline
/devices?device_type=router
/devices?search=Chennai&status=online&device_type=router
```

Search uses the existing case-insensitive device-name matching behavior, not IP
matching. Filtering is performed by FastAPI, not by React. Summary cards always
use a separate full-inventory response. Clear Filters resets all three controls.
Existing `limit` and `offset` behavior remains available in the API, with no
pagination UI or status-editing controls.

## Verification

1. Run `python -m pytest tests/ -q` from the activated backend environment.
2. Open the dashboard and select **Add Device**. Register
   `Chennai-Edge-Router`, type Router, IP `192.168.80.10`.
3. Confirm success feedback, refreshed counts, and persistence after refresh.
4. Repeat the same registration and verify the duplicate error without a new row.
5. Search for `Chennai`, combine status/type filters, and try a search with no
   matches. The full-inventory cards must not change when filtering.
6. Select **Clear Filters** and confirm the full inventory returns.
7. Test a malformed IP, cancel/Escape, and the registration dialog on mobile.
8. Run `npm run build` from `frontend`.

Counts depend on the copied database and any registrations, not the lab's example
totals. Virtual environments, `node_modules`, build outputs and SQLite data remain
excluded from Git; the seed script can recreate the 15 demo records on a new clone.
