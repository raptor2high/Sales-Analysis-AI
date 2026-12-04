# FastAPI server

Run these commands from `artifacts/api-server-python` with Python 3.10 or newer.

```bash
python -m pip install -r requirements.txt
python -m uvicorn src.app:app --host 0.0.0.0 --port 3001 --reload
```

FastAPI serves the dashboard at `http://localhost:3001`. The Vite development server proxies requests to the same port. The app keeps its state in the browser and has no database migrations.

For optional AI chat, copy `.env.example` to `.env` and set `GROQ_API_KEY`. Set `APP_ENV=development` to enable local debug tracebacks.

## API

| Method | Path | Request |
|--------|------|---------|
| GET | `/api/healthz` | Health check |
| POST | `/api/analyze` | Multipart field `file` containing a CSV with date, product, revenue, quantity, and region columns |
| POST | `/api/chat` | JSON with `message`, analysis `context`, and optional conversation `history` |

## Production

Run Uvicorn from this directory. On Render, use this as the web service's **Start Command**, replacing the previous Django or Gunicorn WSGI command. Use `python -m pip install -r requirements.txt` as the **Build Command** if the service root is this directory. Keep the sibling `sales-ai` directory in the deployment so the dashboard and sample CSV are available.

```bash
python -m uvicorn src.app:app --host 0.0.0.0 --port "${PORT:-3001}"
```

Set `APP_ENV=production`. The Render hostname from `RENDER_EXTERNAL_HOSTNAME` is allowed automatically. Set `ALLOWED_HOSTS` to a comma-separated list for additional domains. Existing `DJANGO_ALLOWED_HOSTS` values are accepted when `ALLOWED_HOSTS` is unset. Keep the existing Groq environment variables.

## Tests

```bash
python -m pip install -r requirements-dev.txt
python -m unittest discover -v
```
