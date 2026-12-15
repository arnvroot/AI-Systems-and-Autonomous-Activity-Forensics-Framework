# AI-Agent Forensics

Evidence-grounded monitoring for locally run AI agents. The application stores prompts and controlled tool actions as append-oriented evidence, analyzes activity with explainable rules and Isolation Forest, and provides timeline, integrity, export and report workflows. Simulator mode works without Ollama.



## Requirements

- Windows 10/11 with PowerShell, Python 3.10+ (tested with 3.15), Node.js 20+, npm, and Docker Desktop.
- Ollama with a tool-capable local model for live-agent mode. The default is `qwen2.5:7b`; simulator mode works without Ollama.
- The scripts check for these tools and prepare this project. They do not install Docker Desktop, Node.js, Ollama, or an Ollama model.

## Portable Windows setup and startup

From the project directory in PowerShell, run:

```powershell
ollama run llama3.2:3b
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
.\start.ps1
```

`setup.ps1` creates `.env` from `.env.example` when needed, creates `.venv`, installs Python and frontend project dependencies, starts only this project's PostgreSQL service, waits for the database, and applies Alembic migrations. PostgreSQL listens on host port **5433** and container port **5432** (`5433:5432`), leaving a typical service already using host port 5432 untouched. Ollama stays on the Windows host; setup reports whether the configured model is available without downloading it.

`start.ps1` launches the API and Next.js dashboard as background processes and checks both local URLs. Open [http://127.0.0.1:3000](http://127.0.0.1:3000); API docs are at [http://127.0.0.1:8000/docs](http://127.0.0.1:8000/docs). Logs and process IDs are written under `.run/`. Stop the API and dashboard with:

```powershell
.\stop.ps1
```

The database remains running. To stop this project's PostgreSQL container too, explicitly run `.\stop.ps1 -StopDatabase`. This does not affect containers in other Compose projects.

If PowerShell blocks a local script due to execution policy, allow scripts for only the current PowerShell process, then run the script:

```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
```

The API and frontend run on Windows so the API can reach the existing host Ollama service without creating a second Ollama/model cache in Docker. For a dependency-light smoke run, omit `DATABASE_URL`; SQLite is used as a development fallback. PostgreSQL is the normal database. `NEXT_PUBLIC_API_URL` may be set before starting or building the frontend to override the default API URL.

## Ollama

```powershell
ollama list
Invoke-RestMethod http://localhost:11434/api/tags
```

Set `OLLAMA_BASE_URL` and `OLLAMA_MODEL` only if your local service uses non-default values, then select Ollama local model in Agent Lab or pass `mode: "ollama"` to `/api/agent/run`. The controller validates all six registered tool schemas and enforces a step limit. If Ollama is unavailable, the attempt is preserved as a failed investigation. External HTTP remains simulated; code execution is always simulated.

## Controlled scenarios

In Agent Lab choose normal, significant, suspicious, blocked, failed, or secret. Or call:

```powershell
Invoke-RestMethod -Method Post http://localhost:8000/api/agent/run -ContentType 'application/json' -Body '{"prompt":"Summarize the public handbook","scenario":"normal","mode":"simulator"}'
```

Events are available from `/api/sessions/{id}/events`; hash verification is `POST /api/verify/{id}`. JSON/CSV exports and PDF reports are exposed under `/api/sessions/{id}/export` and `/api/sessions/{id}/report`.

## NVIDIA Nemotron-Agentic-v1 dataset

The bounded ingestion scripts are separate from app startup and default to at most 1,000, with a hard cap of 5,000 trajectories:

```powershell
python scripts/download_dataset.py --subset interactive_agent --limit 1000
python scripts/prepare_dataset.py --input data/raw --output data/processed --limit 1000
$env:DATABASE_URL = "postgresql+psycopg://forensics:forensics@localhost:5433/forensics"
python scripts/train_anomaly.py
```

Raw and processed data are gitignored. The downloader streams only the requested rows from NVIDIA's `interactive_agent` split. Then import the prepared sample with `POST /api/dataset/import`. See [docs/DATASET.md](docs/DATASET.md) for attribution and transformation details.

## Tests

```powershell
pytest backend\tests -q
```

For browser integration tests, start the backend in one terminal, then in `frontend` run `npm install`, `npx playwright install chromium`, and `npm run test:e2e`.

## Security boundaries

All shipped records are synthetic. File access is confined to `sandbox/`; SQL is not accepted from the model; HTTP calls are simulated by default; no unrestricted shell is exposed; event metadata is redacted before persistence. Hash chaining detects modifications but does not alone establish legal admissibility or chain of custody. Do not put production data or credentials in this demonstration.
