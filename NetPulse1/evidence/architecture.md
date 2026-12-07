# NetPulse Architecture

- **Routes:** Accept HTTP requests, validate inputs through Pydantic models, return responses, and translate service errors to HTTP 404 or 409.
- **Service:** Applies business rules, including duplicate detection, missing-device checks, and detecting an online-to-offline transition.
- **Repository:** Owns the in-memory dictionary and alert list, returning copies to prevent accidental mutation.
- **Events:** Creates a UTC-timestamped alert through the repository when the service detects a transition.

These modules form a modular monolith: one FastAPI application is deployed as a single process. A future database repository implementing the same methods can be injected into the service without changing its business rules. In-memory data resets on restart and is not shared across workers.

FastAPI generates `/openapi.json` from the routes and Pydantic models, including examples and response codes; `/docs` presents it as Swagger UI.