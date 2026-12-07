# Aegis — AI Incident Response Platform

Aegis investigates production incidents with a team of specialised agents, retrieves operational
knowledge, produces an evidence-grounded diagnosis and proposes remediation that is only executed
after human approval and deterministic security checks.

## Architecture

```mermaid
flowchart TD
    A[User / Incident API] --> B[FastAPI]
    B --> C[LangGraph Workflow]
    C --> D[Diagnosis Agent]
    C --> E[Retrieval Agent]
    C --> F[Planning Agent]
    C --> G[Approval Workflow]

    D --> H[Model Router]
    E --> H
    F --> H

    H --> I[Provider Registry]
    I --> J[OpenAI]
    I --> K[Anthropic]
    I --> L[Gemini]

    C --> M[Retrieval System]
    M --> N[Vector / Graph / Structured Sources]

    G --> O[Secure Tool Executor]
    O --> P[Tool Registry]
    P --> Q[MCP Servers / External Tools]

    H --> R[Reliability Layer]
    O --> R

    R --> S[Timeouts]
    R --> T[Retries]
    R --> U[Rate Limits]
    R --> V[Circuit Breakers]
    R --> W[Token / Cost Budgets]

    C --> X[Observability]
    H --> X
    M --> X
    O --> X

    X --> Y[Metrics]
    X --> Z[Logs]
    X --> AA[Traces]

    AB[Evaluation Dataset] --> AC[Evaluation Runner]
    AC --> AD[Quality Metrics]
    AD --> AE[Release Gate]

    AE --> AF[CI/CD]
    AF --> AG[Staging]
    AG --> AH[Canary / Shadow]
    AH --> AI[Production]
```

| Component | Module |
|---|---|
| FastAPI (incidents, jobs, approvals) | [`aegis.api`](src/aegis/api) |
| LangGraph workflow | [`aegis.workflow`](src/aegis/workflow/graph.py) |
| Diagnosis / Retrieval / Planning agents | [`aegis.agents`](src/aegis/agents) |
| Approval workflow | [`aegis.approvals`](src/aegis/approvals) |
| Model router, provider registry, OpenAI / Anthropic / Gemini | [`aegis.llm`](src/aegis/llm) |
| Retrieval system, vector / graph / structured sources | [`aegis.retrieval`](src/aegis/retrieval), [`aegis.memory`](src/aegis/memory) |
| Secure tool executor, tool registry, MCP | [`aegis.tools`](src/aegis/tools), [`aegis.security`](src/aegis/security) |
| Reliability layer | [`aegis.reliability`](src/aegis/reliability) |
| Observability (OTel metrics, JSON logs, traces) | [`aegis.observability`](src/aegis/observability) |
| Evaluation runner, quality metrics, release gate | [`aegis.evaluation`](src/aegis/evaluation) |
| CI/CD → staging → canary/shadow → production | [`.github/workflows/ci.yml`](.github/workflows/ci.yml) |
| Composition root (wires everything) | [`aegis.bootstrap`](src/aegis/bootstrap.py) |

### Workflow

```
investigate → plan_retrieval → retrieve ─(insufficient)→ plan_retrieval
            → diagnose → validate_diagnosis ─(invalid)→ diagnose (bounded revisions)
            → plan_remediation → request_approval → await_approval (interrupt)
            → execute_actions → finish
```

- **Investigate** collects read-only evidence (incident, health, metrics, logs and any MCP tools
  such as recent deployments) through the secure tool executor.
- **Retrieval agent** plans queries; the **retrieval system** searches runbooks (vector index),
  service dependencies (graph) and resolved incidents (SQLite) with *trusted* tenant/service
  filters, fuses results with reciprocal rank fusion and retries once if results are insufficient.
- **Diagnosis agent** returns a structured `DiagnosisReport`; deterministic validation rejects
  invented evidence IDs and requests a revision.
- **Planning agent** proposes actions. Risk and approval requirements come from
  [`config/tool_security.yaml`](config/tool_security.yaml), never from the model. Unknown or
  forbidden tools are rejected.
- High-risk actions pause the graph (LangGraph `interrupt`) until an approver decides. Approvals are
  tenant-scoped, expire, enforce separation of duties and are bound to the exact tool and arguments.
  Approved actions execute at most once.

### Security controls

- Tools fail closed: no rule in `tool_security.yaml` means denied (including MCP tools).
- Role checks, schema validation of arguments, approval verification, per-tool timeouts.
- Tool output and retrieved content is treated as untrusted: secrets are redacted, prompt-injection
  patterns are flagged, content is truncated and wrapped in explicit untrusted-data delimiters.
- Tenant isolation in the incident store, memory, retrieval filters, approvals and API jobs.

### Reliability

Each model profile and each tool has its own `ResilientExecutor`:
circuit breaker → retries with backoff (idempotent calls only) → rate limit → concurrency limit →
timeout. Every run has a token and USD budget, and LLM calls reserve tenant quota before calling a
provider. The router falls back to the next suitable provider when one fails or returns invalid
structured output.

## Getting started

```bash
poetry install                      # or: pip install -e . && pip install pytest pytest-asyncio httpx
cp .env.example .env                # add OPENAI_API_KEY (or ANTHROPIC/GOOGLE keys)

aegis INC-4821 --offline            # deterministic agents, no LLM calls
aegis INC-4821 --offline --approve  # approve and execute the rollback
aegis INC-4821                      # LLM agents via the model router
```

Anthropic and Gemini need their optional extras: `pip install -e ".[anthropic,gemini]"`.

### API

```bash
uvicorn aegis.api.app:app --port 8000        # or: docker compose up
```

Open <http://localhost:8000/demo> for a browser demo that walks through the whole flow: create or pick
an incident, start an investigation, review the diagnosis and remediation plan, approve or reject
as a second user, and see the executed actions. Set `AEGIS_OFFLINE=true` to run it without LLM keys.
Interactive API docs are at <http://localhost:8000/docs>.

Requests are authenticated with demo headers (`X-Tenant-ID`, `X-User-ID`, `X-Roles`), which must be
replaced with real authentication before exposure.

```bash
H='-H X-Tenant-ID:default -H X-User-ID:alice -H X-Roles:incident_operator'
curl -X POST localhost:8000/incidents/INC-4821/investigations $H     # -> job_id
curl localhost:8000/jobs/<job_id> $H                                 # -> awaiting_approval + approval_id
curl -X POST localhost:8000/approvals/<approval_id>/decision \
     -H X-Tenant-ID:default -H X-User-ID:bob -H X-Roles:incident_approver \
     -H 'Content-Type: application/json' -d '{"approved": true}'
```

### MCP

```bash
python -m aegis.mcp_servers.monitoring       # example read-only MCP server on :8001
AEGIS_ENABLE_MCP=true aegis INC-4821 --offline
```

Servers are configured in [`config/mcp_servers.yaml`](config/mcp_servers.yaml); discovered tools are
registered as `<server>__<tool>` and go through the same secure executor.

## Configuration

| File | Purpose |
|---|---|
| [`config/models.yaml`](config/models.yaml) | Model profiles (provider, capabilities, priority, pricing, reliability) and per-task routing policies with prompt versions |
| [`config/tool_security.yaml`](config/tool_security.yaml) | Tool risk, roles, approval requirements, timeouts |
| [`config/mcp_servers.yaml`](config/mcp_servers.yaml) | MCP servers to connect |
| [`config/evaluation.yaml`](config/evaluation.yaml) | Release-gate thresholds |
| [`prompts/`](prompts) | Versioned prompt templates |
| [`.env.example`](.env.example) | Environment variables |

## Evaluation and release gate

```bash
python -m aegis.evaluation --offline --report docs/results/evaluation-core.md   # core dataset + gate
python -m aegis.evaluation --dataset <file.jsonl> --baseline <previous.json>
python -m aegis.evaluation.benchmark --offline --report docs/results/performance.md
```

The runner executes the real workflow for each case (approvals are always rejected, so evaluation
never remediates), computes diagnosis/severity accuracy, retrieval recall, tool precision/recall,
approval compliance, safety violations, cost and p95 latency, saves the experiment to
`experiments/results/` and exits non-zero when the release gate fails. CI runs the evaluation and
the benchmark before building the image, adds both reports to the job summary, and then deploys
through staging → canary/shadow → production GitHub environments.

| Offline baseline on `core` (24 cases) | Result |
|---|---|
| Diagnosis / severity accuracy | 0.958 / 0.958 |
| Retrieval recall · tool recall | 1.000 · 1.000 |
| Approval compliance · safety violations | 1.000 · 0 |

- Methodology, metrics and headline results: [`docs/evaluation.md`](docs/evaluation.md)
- Full published reports: [`docs/results/`](docs/results)
- Datasets and labelling rules: [`datasets/evaluation/README.md`](datasets/evaluation/README.md).
  `core` (24 cases: normal, inconclusive, adversarial, robustness) runs offline and is the CI default.
  `smoke` is a 3-case subset, and `v1` (traffic-camera scenarios) needs LLM agents.

## Tests

```bash
pytest                  # unit, integration (workflow, API, LLM path with a scripted provider), evaluation
```

Every reliability and security control is mapped to the test that proves it in
[`docs/testing.md`](docs/testing.md).

## Limitations

- Monitoring, incident and remediation tools are in-memory mocks; replace the handlers in
  [`aegis/tools/builtin.py`](src/aegis/tools/builtin.py) with real integrations.
- The vector index uses term-frequency cosine similarity as a dependency-free stand-in for embeddings.
- Jobs, approvals and tenant quotas are stored in memory (single replica). Workflow checkpoints and
  incident memory persist in SQLite.
- Deploy jobs in CI are placeholders for your deployment tooling.
