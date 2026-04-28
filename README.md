# PromptLens

**Prompt engineering evaluation framework** — run N prompt variants × M Claude models against a golden test set, compute multi-dimensional scorecards, track regressions over time, and get AI-powered rewrite suggestions.

---

## Table of Contents

- [Features](#features)
- [Architecture](#architecture)
- [Prerequisites](#prerequisites)
- [Installation](#installation)
- [Quick Start](#quick-start)
- [Configuration](#configuration)
- [CLI Reference](#cli-reference)
- [API Reference](#api-reference)
- [Web UI](#web-ui)
- [Test Case CSV Format](#test-case-csv-format)
- [Metrics](#metrics)
- [Project Structure](#project-structure)
- [Running Tests](#running-tests)
- [Development](#development)

---

## Features

| Capability | Details |
|---|---|
| **Multi-variant evaluation** | Run N prompt templates × M Claude models in one command |
| **Multi-dimensional scoring** | Accuracy, Brier score, token cost, semantic consistency, latency |
| **deepeval integration** | Answer relevancy, faithfulness, hallucination, G-Eval with custom criteria |
| **RAGAs integration** | Faithfulness, answer relevancy, context precision/recall (activated when CSV has `retrieval_context`) |
| **Regression detection** | Automatic alert when accuracy drops >5% vs the previous run |
| **AI rewrite suggestions** | Claude suggests improved prompt templates when a regression is detected |
| **Live progress** | Server-Sent Events stream progress to CLI and web UI in real time |
| **Cancellation** | Running jobs can be cancelled gracefully at any point |
| **Rate limiting** | Token-bucket rate limiter + exponential backoff retries on Anthropic API calls |
| **Premium dark UI** | Glassmorphism cards, circular donut progress rings, Framer Motion animations, emerald/amber color scheme; dark mode default with light-mode toggle |
| **Changelog** | Per-task run history with delta badges showing metric movement over time |

---

## Architecture

```
┌─────────────────────────────────────────────────────┐
│  CLI (Typer + Rich)           Web UI (React + Vite)  │
│  promptlens init/run/compare  http://localhost:5173   │
└──────────────────┬──────────────────────┬────────────┘
                   │ HTTP / SSE           │ HTTP proxy
       ┌───────────▼──────────────────────▼───────────┐
       │          FastAPI  (port 8000)                 │
       │  /tasks  /variants  /test-cases  /runs        │
       │  BackgroundTasks + asyncio.Semaphore(5)       │
       └──────────┬────────────────────────────────────┘
                  │ SQLAlchemy async (WAL mode)
       ┌──────────▼──────────────┐
       │  SQLite  promptlens.db  │
       └─────────────────────────┘
```

**Evaluation pipeline per cell `(variant × model × test_case)`:**

```
render template → call Claude → score output
    ↓ consistency_k > 1: spawn k-1 extra calls → semantic_consistency
    ↓ deepeval runner  → answer_relevancy, faithfulness, hallucination, G-Eval
    ↓ ragas runner     → faithfulness, answer_relevancy, context_precision/recall
    ↓ aggregate → Scorecard → regression check → SSE events
```

---

## Prerequisites

| Requirement | Version |
|---|---|
| Python | ≥ 3.10 |
| Node.js | ≥ 18 |
| Anthropic API key | Any plan |

---

## Installation

```bash
# 1. Clone and enter the project
git clone https://github.com/your-org/promptlens.git
cd promptlens

# 2. Create a virtual environment and install the package
python -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -e ".[dev]"

# 3. Set your Anthropic API key
cp .env.example .env
# Edit .env and set ANTHROPIC_API_KEY=sk-ant-...

# 4. (Optional) Build the frontend for production use
cd frontend && npm install && npm run build && cd ..
```

---

## Quick Start

```bash
# 1. Create a task and scaffold files
promptlens init my-task --models claude-3-5-haiku-20241022,claude-3-5-sonnet-20241022

# 2. Add test cases (edit tasks/my-task/testcases.csv)
# Required columns: input, expected_output
# Optional:  context, retrieval_context, <any extra template vars>

# 3. Edit the prompt template
# Edit tasks/my-task/variants/variant_1.txt
# Use {{input}} as the placeholder — extra CSV columns become variables too

# 4. Run the evaluation
promptlens run my-task

# 5. Open the web UI
promptlens serve --open
```

---

## Configuration

All settings are read from environment variables or a `.env` file, prefixed with `PROMPTLENS_`.

| Variable | Default | Description |
|---|---|---|
| `PROMPTLENS_ANTHROPIC_API_KEY` | *(also reads `ANTHROPIC_API_KEY`)* | Anthropic API key |
| `PROMPTLENS_DB_URL` | `sqlite+aiosqlite:///./promptlens.db` | SQLAlchemy database URL |
| `PROMPTLENS_TASKS_DIR` | `./tasks` | Directory for scaffolded task files |
| `PROMPTLENS_MAX_CONCURRENCY` | `5` | Max parallel Anthropic calls (semaphore) |
| `PROMPTLENS_MAX_RETRIES` | `3` | Retry attempts on transient API errors |
| `PROMPTLENS_RETRY_BASE_DELAY` | `1.0` | Initial backoff in seconds (doubles each attempt) |
| `PROMPTLENS_REQUESTS_PER_MINUTE` | `60` | Token-bucket rate limit for Anthropic calls |
| `PROMPTLENS_DEFAULT_MODEL` | `claude-3-5-sonnet-20241022` | Fallback model when none specified |

---

## CLI Reference

### `promptlens init <task-name>`

Scaffold a new task: creates the DB row and a `tasks/<name>/` directory.

```bash
promptlens init customer-support \
  --models claude-3-5-haiku-20241022,claude-3-5-sonnet-20241022 \
  --description "Customer support response quality"
```

Generated structure:
```
tasks/customer-support/
├── variants/
│   └── variant_1.txt       # edit your prompt template here
├── testcases.csv           # add input / expected_output rows
└── config.yaml             # task metadata
```

---

### `promptlens run <task-name>`

Execute a full evaluation run with live Rich progress.

```bash
promptlens run customer-support
promptlens run customer-support --models claude-3-5-haiku-20241022
promptlens run customer-support --variants v1,v2 --consistency-k 5
promptlens run customer-support --no-watch          # silent, print table at end
```

| Flag | Default | Description |
|---|---|---|
| `--models` | task default | Comma-separated Claude model IDs |
| `--variants` | `all` | Comma-separated variant names or `all` |
| `--consistency-k` | `3` | Number of times each cell is sampled (≥1) |
| `--watch / --no-watch` | `--watch` | Show live progress bar |

Prints a colour-coded scorecard on completion (green ≥80%, yellow ≥50%, red <50%) and warns on regression.

---

### `promptlens compare <run-id-1> <run-id-2>`

Show metric deltas between two runs.

```bash
promptlens compare 3 5
promptlens compare 3 5 --format json
promptlens compare 3 5 --format csv
```

Deltas are colour-coded: **green** = improvement, **red** = regression.

---

### `promptlens list`

List all tasks.

```bash
promptlens list
promptlens list --format json
```

---

### `promptlens serve`

Start the API server (and open the web UI by default).

```bash
promptlens serve                      # opens http://127.0.0.1:8000
promptlens serve --port 9000 --no-open
promptlens serve --reload             # hot-reload for development
```

---

## API Reference

All endpoints are prefixed with `http://localhost:8000`. Interactive docs at `/docs`.

### Tasks

| Method | Path | Description |
|---|---|---|
| `GET` | `/tasks` | List all tasks |
| `POST` | `/tasks` | Create a task |
| `GET` | `/tasks/{id}` | Get task detail |
| `PATCH` | `/tasks/{id}` | Update task metadata |
| `DELETE` | `/tasks/{id}` | Delete task and all associated data |
| `POST` | `/tasks/{id}/import-csv` | Upload test cases from a CSV file |

### Variants

| Method | Path | Description |
|---|---|---|
| `GET` | `/tasks/{task_id}/variants` | List active variants |
| `POST` | `/tasks/{task_id}/variants` | Create a variant |
| `PATCH` | `/variants/{id}` | Update template (creates a new versioned row) |
| `DELETE` | `/variants/{id}` | Deactivate a variant |

### Test Cases

| Method | Path | Description |
|---|---|---|
| `GET` | `/tasks/{task_id}/test-cases` | List test cases (paginated) |
| `POST` | `/tasks/{task_id}/test-cases` | Create a test case |
| `PATCH` | `/test-cases/{id}` | Update a test case |
| `DELETE` | `/test-cases/{id}` | Delete a test case |

### Runs

| Method | Path | Description |
|---|---|---|
| `POST` | `/tasks/{id}/run` | Trigger a run (async, returns `run_id`) |
| `GET` | `/runs/{id}` | Run detail with scorecards, results, regression info |
| `GET` | `/runs/{id}/status` | **SSE stream** — live progress events |
| `DELETE` | `/runs/{id}` | Cancel a running job |
| `POST` | `/runs/{id}/suggest` | Get Claude rewrite suggestions for variants |
| `GET` | `/tasks/{id}/history` | Run history for a task |

### Trigger run payload

```json
{
  "models": ["claude-3-5-haiku-20241022"],
  "variant_ids": "all",
  "consistency_k": 3,
  "test_case_ids": "all"
}
```

### SSE event shapes

```
event: progress  data: {"completed": 12, "total": 60, "current": {"variant": "v1", "model": "..."}}
event: scorecard_ready  data: {"variant_id": 1, "model": "claude-3-5-haiku-20241022"}
event: completed  data: {"run_id": 42}
event: error  data: {"message": "..."}
event: ping  data: {}
```

---

## Web UI

Start with `promptlens serve --open` or run the Vite dev server separately:

```bash
cd frontend && npm run dev     # http://localhost:5173
```

The dev server proxies `/api/*` → `http://localhost:8000`.

### Design

The UI features a premium dark theme built with glassmorphism cards, smooth Framer Motion animations, and an emerald/amber/orange accuracy color scheme:

- **Slate-950/900 backgrounds** — deep dark canvas with layered depth
- **Glassmorphism cards** — `backdrop-blur` panels with subtle transparent borders
- **Circular donut progress rings** — per-task accuracy displayed as animated SVG rings
- **Color-coded accuracy** — emerald (≥75%), amber (≥50%), orange (<50%)
- **Framer Motion animations** — card hover lift, staggered list entrances, animated progress bar
- **Gradient text** — section headings use CSS gradient text (`✦ Dashboard`)
- **Glowing action buttons** — indigo glow on primary CTAs

### Pages

| Page | Route | Description |
|---|---|---|
| **Dashboard** | `/` | Stats row (total tasks, avg accuracy, runs today, cost) + task cards with circular donut rings, model badges, delta indicators, and quick-run button |
| **New Task** | `/tasks/new` | Create a task with name, description, and model list |
| **Task Detail** | `/tasks/:id` | Pill-tab switcher (Variants · Test Cases · Run History); inline variant editor, CSV drop zone |
| **Run View** | `/runs/:id` | Animated live progress bar, radar chart, colour-coded scorecard table, expandable test case results, regression banner with rewrite suggestion drawer |
| **Changelog** | `/tasks/:id/changelog` | Run timeline with per-metric delta badges (emerald/orange) and regression highlights |

### Theme toggle

Dark mode is the default. Click the **☀️ / 🌙** button at the bottom of the sidebar to toggle. The preference is persisted in `localStorage`.

---

## Test Case CSV Format

```csv
input,expected_output,context,retrieval_context
"What is the capital of France?","Paris","Geography facts","Paris is the capital|France is in Europe"
"Summarise this document","A brief summary",,"chunk1|chunk2|chunk3"
```

| Column | Required | Description |
|---|---|---|
| `input` | ✅ | The user prompt / question fed to the model |
| `expected_output` | ✅ | Ground truth for accuracy scoring. Use `label:0.9` format for Brier score |
| `context` | optional | Activates `deepeval` faithfulness and hallucination metrics |
| `retrieval_context` | optional | Pipe-separated retrieved chunks — activates all RAGAs metrics |
| *any extra column* | optional | Becomes a `{{variable}}` in the prompt template |

### Brier score format

Set `expected_output` to `label:confidence` (e.g. `positive:0.85`) and the model output to the same format to compute a Brier calibration score.

---

## Metrics

### Core metrics (always computed)

| Metric | How | Notes |
|---|---|---|
| **Accuracy** | `cosine(output, expected_output)` via `sentence-transformers/all-MiniLM-L6-v2`; exact match → 1.0 | Primary quality signal |
| **Brier score** | `(confidence − correct)²` | Only computed when `expected_output` is in `label:confidence` format |
| **Token cost** | Anthropic pricing table (`input_tokens × price_in + output_tokens × price_out`) | Cumulative per scorecard |
| **Semantic consistency** | Average pairwise cosine similarity across `consistency_k` outputs | Measures output stability |
| **Latency** | Wall-clock ms per LLM call, averaged in scorecard | |

### deepeval metrics (always attempted)

| Metric | deepeval class | Requires |
|---|---|---|
| Answer relevancy | `AnswerRelevancyMetric` | input + output |
| Faithfulness | `FaithfulnessMetric` | input + output + `context` column |
| Hallucination | `HallucinationMetric` | output + `context` column |
| G-Eval | `GEval(name, criteria)` | input + output; criteria defined in task settings |

deepeval uses your `ANTHROPIC_API_KEY` as the judge and runs fully locally (no deepeval cloud).

### RAGAs metrics (activated when `retrieval_context` column is present)

| Metric | Description |
|---|---|
| Faithfulness | Are the claims in the answer grounded in the retrieved chunks? |
| Answer relevancy | Is the answer relevant to the question? |
| Context precision | Are the retrieved chunks actually useful for the answer? |
| Context recall | Does the retrieval cover everything needed to answer? |

---

## Project Structure

```
promptlens/
├── pyproject.toml              # dependencies + entry point
├── .env.example                # ANTHROPIC_API_KEY=...
│
├── backend/
│   ├── main.py                 # FastAPI app factory
│   ├── config.py               # pydantic-settings
│   ├── database.py             # async SQLAlchemy engine (WAL mode)
│   ├── models/                 # 6 ORM models: Task, PromptVariant, TestCase, Run, RunResult, Scorecard
│   ├── routers/                # tasks, variants, test_cases, runs
│   ├── schemas/                # Pydantic request/response shapes
│   ├── services/
│   │   ├── anthropic_client.py # async LLM wrapper + rate limiter + retries
│   │   ├── embeddings.py       # sentence-transformers (lazy-loaded)
│   │   ├── metrics.py          # accuracy, brier, cost, consistency, aggregation
│   │   ├── deepeval_runner.py  # deepeval integration (pluggable for tests)
│   │   ├── ragas_runner.py     # RAGAs integration (pluggable for tests)
│   │   ├── evaluation.py       # run orchestration + regression detection
│   │   ├── suggest_service.py  # Claude rewrite suggestions
│   │   ├── template_engine.py  # {{variable}} substitution
│   │   ├── csv_import.py       # CSV parsing with column detection
│   │   └── pricing.py          # Anthropic token pricing table
│   └── tasks/
│       └── event_bus.py        # asyncio.Queue SSE pub/sub + cancellation events
│
├── frontend/
│   ├── index.html              # theme init script (prevents flash)
│   ├── vite.config.ts          # Vite + Tailwind v4 + /api proxy
│   └── src/
│       ├── App.tsx             # React Router v6 + QueryClientProvider
│       ├── store/theme.ts      # Zustand dark/light mode (persisted)
│       ├── api/                # types.ts, client.ts (axios), hooks.ts (TanStack Query)
│       ├── components/
│       │   ├── layout/         # AppShell, Sidebar (with theme toggle)
│       │   ├── shared/         # StatusBadge, LoadingSpinner, EmptyState
│       │   ├── task/           # VariantsTab, TestCasesTab, RunHistoryTab
│       │   └── run/            # ScorecardRadar, ScorecardTable, TestCaseList, SuggestionsPanel
│       └── pages/              # Dashboard, NewTask, TaskDetail, RunView, Changelog
│
├── cli/
│   ├── main.py                 # Typer app
│   └── commands/
│       ├── init_cmd.py         # scaffold task directory
│       ├── run_cmd.py          # execute run with Rich live progress
│       ├── compare_cmd.py      # delta table between two runs
│       ├── list_cmd.py         # list all tasks
│       └── serve_cmd.py        # start uvicorn + open browser
│
└── tests/
    ├── test_models.py
    ├── test_template_engine.py
    ├── test_csv_import.py
    ├── test_embeddings.py
    ├── test_pricing.py
    ├── test_metrics.py
    ├── test_api.py
    ├── test_evaluation.py
    ├── test_deepeval_runner.py
    ├── test_ragas_runner.py
    ├── test_suggest_service.py
    ├── test_compare_cmd.py
    └── test_hardening.py
```

---

## Running Tests

```bash
# All tests (107 passing)
pytest

# Specific modules
pytest tests/test_evaluation.py -v
pytest tests/test_hardening.py -v      # retries, rate limiting, cancellation

# With coverage
pytest --cov=backend --cov-report=term-missing
```

All tests use stub LLM clients and in-memory SQLite — **no Anthropic API key required**.

---

## Development

### Backend hot-reload

```bash
source .venv/bin/activate
promptlens serve --reload
```

### Frontend dev server (with HMR)

```bash
cd frontend && npm run dev
# Vite proxies /api → http://localhost:8000
```

### Adding a new metric

1. Compute the value in `backend/services/metrics.py`
2. Add the field to `RunResult.scores` JSON in `evaluation.py`
3. Add the aggregated field to `Scorecard` model and `ScorecardAggregate`
4. Add the column to `ScorecardTable.tsx` and `ScorecardRadar.tsx` (optional axis)
5. Add a migration: `alembic revision --autogenerate -m "add metric"`

### Adding a new CLI command

```bash
# 1. Create cli/commands/my_cmd.py with a function
# 2. Register in cli/main.py:
app.command("my-cmd")(my_cmd.my_command)
```

### Environment variables for local dev

```bash
# .env
ANTHROPIC_API_KEY=sk-ant-...
PROMPTLENS_MAX_CONCURRENCY=10
PROMPTLENS_REQUESTS_PER_MINUTE=100
```

---

## License

MIT
