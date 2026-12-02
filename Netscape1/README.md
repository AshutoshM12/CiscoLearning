# NetPulse

NetPulse is a FastAPI + SQLite device inventory API with a React + TypeScript dashboard.

## Backend

From the project root:

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements-dev.txt
python scripts/seed_devices.py
python -m pytest -q
python -m uvicorn app.main:app --reload
```

The API is available at `http://127.0.0.1:8000/devices` and Swagger at
`http://127.0.0.1:8000/docs`. The seed script is safe to run repeatedly. It adds
the 15 demo devices without changing existing records.

## Dashboard

In another terminal:

```bash
cd frontend
npm install
npm run build
npm run dev
```

Open the Vite URL printed in the terminal (typically `http://localhost:5173`).
The Vite development proxy forwards `/devices` to the FastAPI server.
