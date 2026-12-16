# Folder Agent — React frontend

Vite + React UI for the Folder-Based AI Agent API.

## Run

1. Start the API in Ubuntu (UTM):

```bash
cd /mnt/mac-project
source ~/folder-agent/bin/activate
PYTHONPATH=. uvicorn app.api:app --host 0.0.0.0 --port 8000
```

2. If the UI runs on the Mac, forward port 8000 from the VM or set the VM IP in `.env`:

```bash
# frontend/.env
VITE_API_URL=http://127.0.0.1:8000
```

3. Start the UI:

```bash
cd frontend
npm install
npm run dev
```

Open the URL Vite prints (usually `http://localhost:5173`).

## Features

- Set workspace path and task
- Run analysis (`POST /tasks`)
- List workspace files (`GET /workspace/files`)
- Show final answer, task id, and report path
