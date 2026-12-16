# Folder-Based AI Agent

An AI assistant that analyzes a local project folder, calls tools to read and search files, and can look up OpenAI documentation through an **MCPFS** FUSE mount. It plans with Gemini, runs tools, verifies results, saves memory in SQLite, writes Markdown reports, and exposes a small FastAPI.

## What it can do

- Summarize a project’s structure from a workspace path
- Read and search local files (scoped to the workspace)
- Search and fetch OpenAI docs via MCPFS tools when asked
- Save each run (task id, steps, answer) to SQLite
- Write a Markdown report under `reports/`
- Run from the CLI or over HTTP

## Requirements

- Python 3.9+
- Gemini API key
- For MCPFS docs tools: Linux with FUSE (Ubuntu in **UTM** is recommended on Apple Silicon)

## Project layout

```text
Folder-Based_AI-Agent/
├── app/
│   ├── main.py              # CLI entry
│   ├── api.py               # FastAPI entry
│   ├── agent.py             # plan → execute → verify → summarize → report
│   ├── planner.py
│   ├── executor.py
│   ├── verifier.py
│   ├── llm.py
│   ├── models.py
│   ├── report_writer.py
│   ├── tool_registry.py
│   ├── tools/               # local files + MCPFS bridge
│   └── memory/              # SQLite task history
├── config/settings.py
├── workspace/sample_project/
├── reports/                 # generated Markdown reports
├── frontend/                # React (Vite) UI
├── .env
└── requirements.txt
```

## Setup

### 1. Environment variables

Create or edit `.env` in the project root:

```env
LLM_PROVIDER=gemini
LLM_MODEL=gemini-3.1-flash-lite
GOOGLE_API_KEY=your_key_here

WORKSPACE_PATH=./workspace
MCPFS_MOUNT_PATH=/tmp/openai-docs
```

### 2. Python packages (Ubuntu VM recommended)

On Mac, the project is often shared into the VM at `/mnt/mac-project`. Use a Linux venv in the guest (a Mac-created `.venv` may not work on Ubuntu):

```bash
# After UTM reboot, remount the Mac share if needed:
sudo mkdir -p /mnt/mac-project
sudo mount -t 9p -o trans=virtio,version=9p2000.L,rw share /mnt/mac-project

python3 -m venv ~/folder-agent --prompt folder-agent
source ~/folder-agent/bin/activate
cd /mnt/mac-project
pip install -r requirements.txt
```

If writing into `reports/` fails with Permission denied, on the Mac host run:

```bash
chmod 777 reports
```

### 3. MCPFS mount (optional, for docs tools)

```bash
mkdir -p /tmp/openai-docs
/home/developer/mcpfs/target/release/mcpfs-fusefs mount \
  https://developers.openai.com/mcp \
  /tmp/openai-docs &

ls /tmp/openai-docs/tools/
```

You should see tools such as `search_openai_docs` and `fetch_openai_doc`.

If you see `Transport endpoint is not connected`:

```bash
fusermount3 -u /tmp/openai-docs
mkdir -p /tmp/openai-docs
```

Then mount again.

## CLI usage

```bash
cd /mnt/mac-project
source ~/folder-agent/bin/activate

PYTHONPATH=. python -m app.main \
  --workspace /mnt/mac-project/workspace/sample_project \
  --task "Analyze this FastAPI project and summarize its structure"
```

Analyze a different folder:

```bash
PYTHONPATH=. python -m app.main \
  --workspace /mnt/mac-project \
  --task "Summarize this project's structure and what the main modules do"
```

Force MCPFS docs tools (mount must be up):

```bash
PYTHONPATH=. python -m app.main \
  --workspace /mnt/mac-project \
  --task "Use search_openai_docs to find info about the Responses API streaming, then summarize it. You must call search_openai_docs."
```

Full JSON output:

```bash
PYTHONPATH=. python -m app.main \
  --workspace /mnt/mac-project/workspace/sample_project \
  --task "Analyze this project" \
  --json
```

## API usage

Start the server:

```bash
cd /mnt/mac-project
source ~/folder-agent/bin/activate
PYTHONPATH=. uvicorn app.api:app --host 0.0.0.0 --port 8000
```

In another shell (or after `Ctrl+Z` then `bg`):

```bash
# Health
curl -s http://127.0.0.1:8000/

# List workspace files
curl -s "http://127.0.0.1:8000/workspace/files?workspace=/mnt/mac-project/workspace/sample_project"

# Run a task (can take 1–2 minutes)
curl -v --max-time 300 -X POST http://127.0.0.1:8000/tasks \
  -H "Content-Type: application/json" \
  -d '{"task":"Analyze this FastAPI project and summarize its structure","workspace":"/mnt/mac-project/workspace/sample_project"}'

# Status / result (use task_id from the POST response)
curl -s http://127.0.0.1:8000/tasks/TASK_ID
curl -s http://127.0.0.1:8000/tasks/TASK_ID/result
```

Interactive docs: [http://127.0.0.1:8000/docs](http://127.0.0.1:8000/docs)

## React frontend

```bash
cd frontend
cp .env.example .env   # set VITE_API_URL if the API is not on 127.0.0.1:8000
npm install
npm run dev
```

Open [http://localhost:5173](http://localhost:5173). Start the API with `--host 0.0.0.0` first. If the UI is on the Mac and the API is in UTM, port-forward 8000 or put the VM IP in `frontend/.env`.

## Outputs

| Output | Location |
|--------|----------|
| Markdown reports | `reports/project_analysis_YYYYMMDD_HHMMSS.md` |
| Task memory (SQLite) | `~/folder-agent-data/agent_memory.db` (Ubuntu home; Mac share often blocks DB writes) |

## How a run works

1. List files in the workspace  
2. Gemini builds a tool plan  
3. Tools run (local and/or MCPFS)  
4. Verifier checks results (one retry if paths were wrong)  
5. Gemini writes a final answer  
6. Memory + Markdown report are saved  

## Smoke tests

```bash
PYTHONPATH=. python app/test_local_files.py
PYTHONPATH=. python app/test_tool_registry.py   # needs MCPFS mounted for MCP tools
```

## Notes

- Edit project files on the **Mac** (Cursor). The Ubuntu guest may not have write access to the shared folder except where permissions allow (e.g. `reports/` after `chmod`).
- Prefer a Linux venv under `~/folder-agent` inside the VM.
- After each UTM reboot: remount the Mac share (9p) and remount MCPFS if you need docs tools.
