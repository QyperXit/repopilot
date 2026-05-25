# RepoPilot

RepoPilot is a small FastAPI coding assistant for understanding unfamiliar repositories. It uses OpenAI tool calling to search, read, inspect, and test a configured workspace.

## What It Proves

- FastAPI backend design
- OpenAI Responses API tool calling
- Safe local tool execution
- Repo search and file-grounded answers
- Constrained test execution

## Quick Start

Install dependencies:

```bash
cd /home/qyper/Desktop/Nobara-VsCode/main/extensions/rag/repopilot
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

Create local config:

```bash
cp .env.example .env
```

Edit `.env`:

```bash
OPENAI_API_KEY=your-api-key
OPENAI_MODEL=gpt-5.4-mini
REPOPILOT_WORKSPACE=/home/qyper/Desktop/Nobara-VsCode/main/extensions/rag
```

Run checks:

```bash
python -m pytest -q
```

Start the API:

```bash
uvicorn main:app --reload --port 8001
```

In a second terminal:

```bash
curl http://127.0.0.1:8001/health
```

Expected:

```json
{"status":"ok"}
```

Ask a repo question:

```bash
curl -X POST http://127.0.0.1:8001/ask \
  -H "Content-Type: application/json" \
  -d '{"question":"What files are in this repo and what does this project look like?"}'
```

The response should include:

- `answer`: the assistant's grounded answer
- `tool_calls`: the repo tools it used
- `model`: the configured OpenAI model

## Configuration

```bash
OPENAI_API_KEY=your-api-key
OPENAI_MODEL=gpt-5.4-mini
REPOPILOT_WORKSPACE=/path/to/repo
REPOPILOT_MAX_FILE_LINES=220
REPOPILOT_TOOL_TIMEOUT_SECONDS=20
```

If `REPOPILOT_WORKSPACE` is not set, RepoPilot uses the current working directory.

## Example Questions

```text
What does this repo do?
Where is the API entrypoint?
Find the auth implementation.
What files would I edit to add a new endpoint?
Search for TODOs and summarize the technical debt.
Run tests for the API layer and summarize failures.
```

## Safety Model

RepoPilot can read and search only inside the configured workspace. It does not edit files or run arbitrary shell commands. The only command-style tool is `run_tests`, which runs `python -m pytest` with an optional workspace-local target path.
