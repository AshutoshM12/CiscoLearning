# NetPulse Capstone 02

Hands-on 2 continues the educational in-memory monitoring API. Probes are simulated; the app does not contact devices or persist data.

## Run

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
uvicorn app.main:app --reload
```

Open http://127.0.0.1:8000/docs. Run tests with `python -m pytest -q` from the project root.
Run the sequential/concurrent I/O demo from the project root with `python -m examples.async_probe_demo`.

## Swagger walkthrough

In POST /devices, choose Try it out and submit:

```json
{"device_id":"RTR-101","name":"Branch Router","device_type":"router","ip_address":"192.168.10.1","status":"online"}
```

Expect 201. Register `SW-102` as a switch at `192.168.10.2`. GET /devices/summary reports the device totals and sorted unique types. In PATCH /devices/{device_id}/status, enter `RTR-101` and submit `{"status":"offline"}` twice; each returns 200 and GET /alerts returns exactly one alert. GET /devices/RTR-101/probe returns a deterministic simulated result without changing status or creating alerts. Registering the same ID again returns 409. Restarting the server clears all devices and alerts.

## Architecture

NetPulse is one deployable modular monolith: its layers run together in a single FastAPI application. Routes handle HTTP; the service applies registration, summary, and status-transition rules; the repository owns in-memory device and alert storage through the `DeviceRepository` Protocol; and the event hook creates an alert with a UTC timestamp. A future database repository can implement the same methods and be injected into the service without changing its business rules. Storage is process-local and is not shared between multiple server workers.

FastAPI generates `/openapi.json` from route declarations and Pydantic models, including validation, examples, and documented response codes; Swagger UI renders that schema at `/docs`.

## In-memory reset

Device and alert data are stored only in process memory and are cleared when the application restarts. The asynchronous probe is a safe simulation and never changes status or creates alerts.