# PromptLens

Run N prompt variants × M Claude models against a test set, score the results across multiple dimensions, track regressions over time, and get AI-powered rewrite suggestions.

---

## Prerequisites

- Python ≥ 3.10, Node.js ≥ 18
- `ANTHROPIC_API_KEY` in your environment

## Installation

```bash
python -m venv .venv && source .venv/bin/activate
pip install -e .
alembic upgrade head

cd frontend && npm install
```

## Quick Start

```bash
# 1. Create a task
promptlens init my-task --models claude-3-5-haiku-20241022

# 2. Upload test cases (CSV with input, expected_output columns)
# Use the web UI or API: POST /tasks/{id}/import-csv

# 3. Run evaluation
promptlens run my-task

# 4. Open the web UI
promptlens serve
```

---

## CLI

| Command | Description |
|---|---|
| `promptlens init <name>` | Create a task and scaffold its directory |
| `promptlens run <name>` | Run evaluation with live progress |
| `promptlens compare <run1> <run2>` | Delta table between two runs |
| `promptlens list` | List all tasks |
| `promptlens serve` | Start API + open web UI |

## Configuration

Copy `.env.example` → `.env` and set your key:

```
ANTHROPIC_API_KEY=sk-ant-...
```

Optional settings (via env or `pyproject.toml`):

| Variable | Default | Description |
|---|---|---|
| `PROMPTLENS_DATABASE_URL` | `sqlite+aiosqlite:///promptlens.db` | Database URL |
| `PROMPTLENS_MAX_CONCURRENCY` | `5` | Parallel Anthropic calls |
| `PROMPTLENS_REQUESTS_PER_MINUTE` | `60` | Rate limit |
| `PROMPTLENS_MAX_RETRIES` | `3` | Retry attempts on transient errors |

---

## Test Case CSV Format

```csv
input,expected_output,context,retrieval_context
"What is the capital of France?","Paris","Geography facts","Paris is the capital|France is in Europe"
```

| Column | Required | Notes |
|---|---|---|
| `input` | ✅ | Prompt sent to the model |
| `expected_output` | ✅ | Ground truth. Use `label:0.9` format for Brier score |
| `context` | optional | Enables faithfulness/hallucination metrics |
| `retrieval_context` | optional | Pipe-separated chunks — enables all RAGAs metrics |
| *extra columns* | optional | Become `{{variable}}` template variables |

---

## Metrics

**Core** (always computed): accuracy (semantic cosine), Brier score, token cost USD, semantic consistency, latency

**deepeval** (always attempted): answer relevancy, faithfulness, hallucination, G-Eval with custom criteria

**RAGAs** (when `retrieval_context` is present): faithfulness, answer relevancy, context precision, context recall

All deepeval/RAGAs judging uses your own `ANTHROPIC_API_KEY` — no third-party cloud.

---

## Web UI

```bash
cd frontend && npm run dev   # http://localhost:5173 (proxies /api → :8000)
```

| Page | Route |
|---|---|
| Dashboard — stats row, task cards with accuracy rings | `/` |
| Task detail — variants, test cases, run history | `/tasks/:id` |
| Run view — live progress, radar chart, scorecard table, suggestions | `/runs/:id` |
| Changelog — run timeline with delta badges | `/tasks/:id/changelog` |

Dark mode is the default. Toggle with ☀️/🌙 in the sidebar.

---

## Running Tests

```bash
pytest
```
