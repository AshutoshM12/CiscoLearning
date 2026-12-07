# NetPulse Capstone 03

Hands-on 3 adds local SQLite persistence to the educational NetPulse API. Device probes remain simulated; the app does not contact real devices.

## Run

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
uvicorn app.main:app --reload
```

Open http://127.0.0.1:8000/docs. Run tests with `python -m pytest -q` from the project root. The SQLite database is created as `netpulse.db` on app startup and is ignored by Git.

Run the isolated CRUD demonstration with `python -m examples.sqlite_crud_demo`. It creates a temporary database and never deletes or changes the application database.

## Swagger walkthrough

Use POST /devices to register `RTR-101` and `SW-102`; use GET /devices/summary to inspect totals. PATCH `RTR-101` to offline and check GET /alerts for one alert. Repeat the patch and verify there is still only one alert. GET /devices/RTR-101/probe returns a simulated result without changing status or creating alerts. Restart Uvicorn without deleting `netpulse.db`, then confirm devices and alerts remain.

Example POST body:

```json
{"device_id":"RTR-101","name":"Branch Router","device_type":"router","ip_address":"192.168.10.1","status":"online"}
```

Expect 201 for a new ID; a duplicate returns 409 and a missing ID returns 404. SQLite operations stay behind the existing `DeviceRepository` contract, and request-scoped sessions own commit/rollback. Status and its transition alert are staged in the same transaction, so both persist or both roll back.

## Architecture

NetPulse remains one deployable modular monolith. Routes handle HTTP; the service applies registration, summary, and status-transition rules; `SQLAlchemyDeviceRepository` implements the `DeviceRepository` Protocol; and the event hook creates an alert with a UTC timestamp. The SQLite engine and ORM mappings live in `app/db`, while commits and rollbacks are owned by the session dependency rather than the service or repository.

FastAPI generates `/openapi.json` from route declarations and Pydantic models; Swagger UI renders it at `/docs`.

## Python runtime

Uvicorn is the ASGI server and FastAPI is the ASGI application. ASGI supports asynchronous endpoints such as the simulated probe. The probe route offloads its synchronous SQLAlchemy lookup to a worker thread before awaiting the simulation, so it does not block the event loop. The other SQLAlchemy-backed routes are synchronous `def` handlers, which FastAPI runs in its thread pool. This differs from the older synchronous WSGI request interface, which does not provide ASGI's native async request model.

SQLite records persist across application restarts. The local `netpulse.db` file is created in the project root and must not be submitted.