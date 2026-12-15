# Local deployment

Copy `.env.example` to `.env`, then run `docker compose up --build`. The frontend is available at `http://localhost:5173`; API health is at `http://localhost:8000/api/health/`.

PostgreSQL and Redis have health checks. The API waits for those checks before starting. The optional Celery worker is started with `docker compose --profile tasks up --build`.

This Compose file is for development. Before deployment, use a production WSGI server, a built static frontend, managed or backed-up PostgreSQL, private object storage, TLS termination, strong environment secrets, and production Django settings. Do not expose the development database port or Django development server publicly.

The frontend uses the same-origin `/api` path by default. In production, configure the web server to forward `/api` to Django, or set `VITE_API_BASE_URL` to the API's public URL when building the frontend. The Vite proxy is only for development. Existing Compose `.env` files should use `VITE_API_BASE_URL=/api` for the development proxy.
