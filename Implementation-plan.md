# PromptLens — Implementation Plan

## Context
Prompt engineering advice is anecdotal and lacks standardized benchmarking. PromptLens solves this by running N prompt variants × M models against a golden test set, computing a multi-dimensional scorecard, tracking results over time, and using Claude to suggest rewrites on regression. This is a greenfield personal project.

---

## Tech Stack
| Layer | Choice |
|---|---|
| Backend | Python 3.12 + FastAPI + SQLAlchemy 2 (async) + aiosqlite |
| CLI | Typer + Rich |
| LLM | Anthropic Python SDK (Claude only, with prompt caching) |
| Embeddings | sentence-transformers `all-MiniLM-L6-v2` (in-process, lazy-loaded) |
| Eval framework | deepeval (LLM output quality metrics + G-Eval) |
| RAG metrics | ragas (faithfulness, answer relevancy, context precision/recall — activated when CSV has `retrieval_context` column) |
| Database | SQLite (WAL mode) via Alembic migrations |
| Frontend | React 18 + TypeScript + Vite + TailwindCSS |
| Charts | Recharts (RadarChart) |
| Data fetching | TanStack Query v5 |
| State | Zustand |

---

## Project Structure

```
promptlens/
├── pyproject.toml                  # deps + entry point: promptlens = "cli.main:app"
├── .env.example                    # ANTHROPIC_API_KEY=...
├── backend/
│   ├── main.py                     # FastAPI app factory + lifespan
│   ├── config.py                   # pydantic-settings
│   ├── database.py                 # async engine, get_session, WAL pragma
│   ├── models/                     # SQLAlchemy ORM (6 files)
│   │   ├── task.py
│   │   ├── prompt_variant.py
│   │   ├── test_case.py
│   │   ├── run.py
│   │   ├── run_result.py
│   │   └── scorecard.py
│   ├── schemas/                    # Pydantic request/response shapes
│   ├── routers/                    # tasks, variants, test_cases, runs, suggest
│   ├── services/
│   │   ├── anthropic_client.py     # async wrapper + pricing table
│   │   ├── embeddings.py           # lazy-load sentence-transformers
│   │   ├── metrics.py              # accuracy, brier, cost, consistency (core)
│   │   ├── deepeval_runner.py      # wraps deepeval metrics + G-Eval per task criteria
│   │   ├── ragas_runner.py         # wraps ragas.evaluate(); no-op if no retrieval_context
│   │   ├── template_engine.py      # {{variable}} substitution
│   │   ├── suggest_service.py      # Claude rewrite suggestions
│   │   └── evaluation.py          # run orchestration
│   ├── tasks/
│   │   └── run_executor.py         # async loop + SSE queue + cancellation
│   └── alembic/                    # migrations
├── frontend/
│   ├── vite.config.ts
│   ├── tailwind.config.ts
│   └── src/
│       ├── App.tsx                 # React Router v6
│       ├── store.ts                # Zustand
│       ├── api/                    # TanStack Query hooks
│       ├── pages/
│       │   ├── Dashboard.tsx
│       │   ├── TaskDetail.tsx
│       │   ├── RunView.tsx
│       │   └── Changelog.tsx
│       └── components/
│           ├── layout/             # AppShell, Sidebar, TopBar
│           ├── dashboard/          # TaskCard, HealthIndicator
│           ├── task/               # VariantTab, TestCasesTab, RunHistoryTab
│           ├── run/                # RadarChart, ScorecardTable, TestCaseRow, RegressionBanner
│           ├── changelog/          # RunTimeline, DeltaBadge, RegressionEntry
│           └── shared/             # StatusBadge, LoadingSpinner, ErrorBoundary
└── cli/
    ├── main.py                     # Typer app
    └── commands/                   # init_cmd, run_cmd, compare_cmd, serve_cmd
```

---

## Data Models

### Task
```
id, name (unique), description, model_list (JSON),
eval_criteria (JSON),   # list of G-Eval criteria defined per task
  e.g. [{"name": "Conciseness", "criteria": "Is the response concise and factual?", "weight": 1.0}]
created_at, updated_at
→ has many: PromptVariant, TestCase, Run
```

### PromptVariant
```
id, task_id, name, template_text, version, is_active, created_at
PATCH creates a new versioned row (old is_active=False) — preserves historical accuracy
UniqueConstraint(task_id, name, version)
```

### TestCase
```
id, task_id, input, expected_output, context (Text, nullable),
retrieval_context (JSON, nullable),   # list of retrieved chunks for RAGAs metrics
metadata_ (JSON), created_at

CSV columns:
  required:  input, expected_output
  optional:  context              → used by deepeval HallucinationMetric
             retrieval_context    → pipe-separated chunks, parsed into JSON list; activates RAGAs metrics
             <any extra>          → stored in metadata_ as template variables
Brier-capable format: expected_output = "label:0.9" (parsed at scoring time)
```

### Run
```
id, task_id, triggered_at, completed_at, status (enum), config_snapshot (JSON), error_message
Status: pending | running | completed | failed | cancelled
```

### RunResult
```
id, run_id, variant_id, test_case_id, model, raw_output,
consistency_outputs (JSON array), input_tokens, output_tokens, latency_ms,
scores (JSON),   # all per-result scores, e.g.:
  {
    "accuracy": 0.91,               # sentence-transformers cosine sim
    "brier": null,                  # null if not label:confidence format
    "token_cost_usd": 0.0012,
    "semantic_similarity": 0.88,
    "answer_relevancy": 0.87,       # deepeval
    "faithfulness": 0.93,           # deepeval (requires context)
    "hallucination": 0.05,          # deepeval (requires context)
    "g_eval_scores": {"Conciseness": 0.82, ...},  # deepeval G-Eval per criterion
    "ragas_faithfulness": 0.91,     # ragas (only when retrieval_context present)
    "ragas_answer_relevancy": 0.88,
    "ragas_context_precision": 0.76,
    "ragas_context_recall": 0.83
  }
attempt_index (0=primary, 1..K-1=consistency reps)
```

### Scorecard
```
id, run_id, variant_id, model,
# Core axes (always computed)
accuracy, brier_score (nullable), token_cost_usd, semantic_consistency, avg_latency_ms,
# deepeval metrics (aggregated averages across test cases)
deepeval_answer_relevancy (nullable), deepeval_faithfulness (nullable),
deepeval_hallucination (nullable), deepeval_g_eval (JSON: {criterion: avg_score}),
# RAGAs metrics (nullable — only when retrieval_context present)
ragas_faithfulness (nullable), ragas_answer_relevancy (nullable),
ragas_context_precision (nullable), ragas_context_recall (nullable),
# Meta
sample_count, computed_at
UniqueConstraint(run_id, variant_id, model)
```

---

## Metrics Definitions

### Core metrics (always computed)
| Axis | Metric | Source | Computation |
|---|---|---|---|
| Accuracy | Semantic accuracy | sentence-transformers | cosine(output, expected_output); exact-match override = 1.0 |
| Calibration | Brier score | custom | `(confidence − correct)²`; null if no `label:confidence` test cases |
| Cost | Token cost USD | custom | `input_tokens × price_in + output_tokens × price_out` (Anthropic pricing table) |
| Consistency | Semantic consistency | sentence-transformers | Run K times; avg pairwise cosine similarity of outputs |
| Speed | Avg latency | custom | `avg_latency_ms` across test cases |

### deepeval metrics (always computed, runs async via `asyncio.to_thread`)
| Metric | deepeval class | Requires |
|---|---|---|
| Answer Relevancy | `AnswerRelevancyMetric` | input + output |
| Faithfulness | `FaithfulnessMetric` | input + output + `context` column |
| Hallucination | `HallucinationMetric` | output + `context` column |
| G-Eval (per criterion) | `GEval(name, criteria, evaluation_params)` | input + output; criteria defined in `Task.eval_criteria` |

deepeval uses Claude (via `ANTHROPIC_API_KEY`) as the judge model. Set `deepeval.login(api_key=None)` to bypass deepeval cloud and run locally.

### RAGAs metrics (activated only when CSV has `retrieval_context` column)
| Metric | ragas metric | Requires |
|---|---|---|
| Faithfulness | `ragas.metrics.faithfulness` | output + retrieval_context |
| Answer Relevancy | `ragas.metrics.answer_relevancy` | input + output |
| Context Precision | `ragas.metrics.context_precision` | input + retrieval_context + expected_output |
| Context Recall | `ragas.metrics.context_recall` | retrieval_context + expected_output |

RAGAs evaluation runs via `ragas.evaluate(dataset)` wrapping the test cases for a given (variant, model) into a HuggingFace Dataset.

### Radar chart axes
The radar always shows 5 configurable axes. Default selection:
- `accuracy` (core)
- `deepeval_answer_relevancy`
- `semantic_consistency` (core)
- `deepeval_faithfulness` (or `ragas_faithfulness` if RAG task)
- `token_cost_usd` (inverted)

User can reconfigure the 5 axes per task in Task settings.

**Normalization**: min-max across all scorecards in the same run. Cost, latency axes inverted (`1 / (value + ε)`) so "outward = better" on all axes.

---

## API Routes

```
# Tasks
GET    /tasks
POST   /tasks
GET    /tasks/{id}
PATCH  /tasks/{id}
DELETE /tasks/{id}
POST   /tasks/{id}/import-csv          # multipart CSV upload

# Variants
GET    /tasks/{task_id}/variants
POST   /tasks/{task_id}/variants
PATCH  /variants/{id}                  # creates new version
DELETE /variants/{id}

# Test Cases
GET    /tasks/{task_id}/test-cases     # paginated
POST   /tasks/{task_id}/test-cases
PATCH  /test-cases/{id}
DELETE /test-cases/{id}

# Runs
POST   /tasks/{id}/run                 # async, returns {run_id, status}
GET    /runs/{id}                      # full detail + scorecards + results
GET    /runs/{id}/status               # SSE stream of progress events
DELETE /runs/{id}                      # cancel
GET    /tasks/{id}/history             # changelog with deltas vs previous run

# Suggestions
POST   /runs/{id}/suggest              # {variant_ids: int[]} → [{suggested_rewrite, rationale}]
```

### Key schemas
```python
# Trigger run
class RunConfig(BaseModel):
    models: list[str] = ["claude-3-5-sonnet-20241022"]
    variant_ids: list[int] | Literal["all"] = "all"
    consistency_k: int = Field(3, ge=1, le=10)
    test_case_ids: list[int] | Literal["all"] = "all"

# SSE events
# {"event": "progress", "completed": 12, "total": 60, "current": {...}}
# {"event": "scorecard_ready", "variant_id": 1, "model": "..."}
# {"event": "completed", "run_id": 42}
# {"event": "error", "message": "..."}
```

---

## CLI Commands

```bash
promptlens init <task-name> [--models claude-3-5-sonnet-20241022] [--description "..."]
# → scaffolds tasks/<name>/{variants/variant_1.txt, testcases.csv, config.yaml}
# → inserts Task row into DB

promptlens run <task-name> [--models m1,m2] [--variants all] [--consistency-k 3] [--watch/--no-watch]
# → async execution with Rich Live progress
# → prints scorecard table on completion
# → warns on regression vs previous run

promptlens compare <run-id-1> <run-id-2> [--format table|json|csv]
# → Rich delta table, red/green per metric

promptlens serve [--port 8000] [--host 127.0.0.1] [--open/--no-open]
# → uvicorn + serves built frontend from dist/

promptlens list [--format table|json]
# → all tasks with latest run status
```

---

## Frontend Pages

### Dashboard (`/`)
TaskCard grid → each card shows: task name, health dot (green/yellow/red on latest accuracy), model badges, last run timestamp, quick-run button.

### Task Detail (`/tasks/:id`)
Header with TriggerRunButton (opens RunConfigModal). Tabs:
- **Variants** — VariantCard list with template preview, edit/add
- **Test Cases** — CSV upload zone, paginated table
- **Run History** — links to run views

### Run View (`/runs/:id`)
- `LiveProgressBar` driven by SSE while status=running
- `RegressionBanner` (conditional) with SuggestRewritesButton
- `RadarChart` (Recharts, 5 axes) + variant/model selector
- `ScorecardTable` — sortable, color-coded deltas vs previous run
- `TestCaseList` — expandable rows showing input/expected/actual/scores
- `SuggestionsPanel` — appears after `/suggest` call, shows diff-highlighted rewrites

### Changelog (`/tasks/:id/changelog`)
`RunTimeline` — newest-to-oldest entries with `DeltaBadge` per metric, regression entries red-highlighted, compare-mode checkbox to select 2 runs and show delta table.

---

## Key Design Decisions

**Async execution**: `POST /tasks/{id}/run` returns immediately, BackgroundTasks runs the async executor. Module-level `dict[run_id → asyncio.Queue]` feeds SSE clients. `asyncio.Semaphore(5)` caps concurrent Anthropic calls. `dict[run_id → asyncio.Event]` enables cancellation.

**Template engine**: Simple regex `{{variable}}` substitution (not Jinja2). `{{input}}` is required; extra CSV columns become additional variables. Validated at save time.

**Embeddings**: `sentence-transformers` (`all-MiniLM-L6-v2`) loaded once lazily; runs in `asyncio.to_thread` to avoid blocking. Expected-output embeddings cached per test_case_id.

**Prompt caching**: Anthropic `cache_control: {"type": "ephemeral"}` on system prompt block when running the same variant across many test cases — reduces token cost ~90% on repeated system prompt tokens.

**Variant versioning**: `PATCH /variants/{id}` creates a new version row, deactivates old. Historical runs reference frozen template text.

**SQLite WAL mode**: Applied at startup so SSE reader and run executor connections don't block each other.

**deepeval integration**: `deepeval_runner.py` builds `LLMTestCase(input, actual_output, expected_output, context)` objects and runs metrics synchronously in `asyncio.to_thread`. G-Eval criteria from `Task.eval_criteria` are instantiated as `GEval(name, criteria, evaluation_params=[LLMTestCaseParams.INPUT, LLMTestCaseParams.ACTUAL_OUTPUT])`. deepeval cloud is disabled (`deepeval.login(api_key=None)`) — all judging runs via the project's own `ANTHROPIC_API_KEY`.

**RAGAs integration**: `ragas_runner.py` checks whether any test case in the batch has a non-null `retrieval_context`. If yes, it builds a `datasets.Dataset` with columns `[question, answer, contexts, ground_truth]` and calls `ragas.evaluate(dataset, metrics=[...])`. If no test cases have `retrieval_context`, the function returns immediately with all RAGAs scores as `null`.

**G-Eval and RAGAs LLM calls are not counted in token cost** (they use the same API key but their token usage cannot be cleanly attributed to a variant). A note is displayed in the UI scorecard footer.

---

## Implementation Phases

| Phase | What | Days |
|---|---|---|
| 1 | DB schema (incl. new fields: eval_criteria, context, retrieval_context), migrations, template engine | 1–2 |
| 2 | CLI scaffold, CSV import (incl. context/retrieval_context columns), CRUD endpoints | 3–4 |
| 3 | Core evaluation engine: Anthropic calls, sentence-transformers metrics, SSE, scorecard aggregation, regression detection | 5–7 |
| 4 | deepeval integration (answer relevancy, faithfulness, hallucination, G-Eval) | 8 |
| 5 | RAGAs integration (faithfulness, answer relevancy, context precision/recall) | 9 |
| 6 | Suggestion engine, `/suggest` endpoint, `compare` CLI | 10 |
| 7 | Frontend: Dashboard, Task Detail (G-Eval criteria editor), Run View (configurable radar axes, full metric table) | 11–13 |
| 8 | Changelog view, `serve` opens browser, CLI polish | 14 |
| 9 | Hardening: retries, rate limiting, cancellation, prompt caching | 15–16 |

---

## Verification Plan

1. `pip install -e .` → `promptlens init test-task` scaffolds directory + DB row
2. Drop a CSV with columns `input, expected_output, context` (10 rows), run `promptlens run test-task`
3. Observe Rich live progress → scorecard table shows core + deepeval metrics (answer_relevancy, faithfulness, hallucination)
4. Drop a second CSV with `retrieval_context` column → verify RAGAs columns populate in scorecard
5. Add a G-Eval criterion via Task settings UI → re-run → G-Eval score appears in per-test-case breakdown
6. `promptlens serve` → browser opens → Run View shows configurable radar chart; switch axes to include RAGAs faithfulness
7. Modify a variant to be worse, re-run → regression banner appears, `compare` CLI shows red deltas
8. Click "Suggest Rewrites" → SuggestionsPanel shows Claude rewrite with rationale
9. Navigate to Changelog → delta badges show regression correctly across all metric groups
