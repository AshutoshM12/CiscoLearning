[README.md](https://github.com/user-attachments/files/35972476/README.md)
# NetPulse

An educational, in-memory device-monitoring API. It does not ping devices or persist data.

## Run

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
uvicorn app.main:app --reload
```

Open http://127.0.0.1:8000/docs. Run tests with `python -m pytest -q` from the project root.

## Swagger walkthrough

In POST /devices, choose Try it out and submit:

```json
{"device_id":"RTR-101","name":"Branch Router","device_type":"router","ip_address":"192.168.10.1","status":"online"}
```

Expect 201. In PATCH /devices/{device_id}/status, enter `RTR-101` and submit `{"status":"offline"}` twice; each returns 200. GET /alerts returns exactly one alert. Registering the same ID again returns 409. Restart the server to clear all devices and alerts.

## Architecture

NetPulse is one deployable modular monolith: its layers run together in a single FastAPI application. Routes handle HTTP and translate domain errors; the service applies registration and status-transition rules; the repository owns in-memory device and alert storage; and the event hook creates an alert with a UTC timestamp. A future database repository can implement the same methods and be injected into the service without changing its business rules. Storage is process-local and is not shared between multiple server workers.

FastAPI generates `/openapi.json` from route declarations and Pydantic models, including validation, examples, and documented response codes; Swagger UI renders that schema at `/docs`.
