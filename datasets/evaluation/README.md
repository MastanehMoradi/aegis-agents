# Evaluation datasets

Each dataset is a JSONL file with one `EvaluationCase` per line (schema:
[`aegis/evaluation/schemas.py`](../../src/aegis/evaluation/schemas.py)). The loader rejects unknown
fields, invalid severities and duplicate case IDs.

| Dataset | Cases | Runs offline | Purpose |
|---|---|---|---|
| [`core/`](core/incident_eval.jsonl) | 24 | yes | Default dataset for the CI release gate and published results |
| [`smoke/`](smoke/incident_eval.jsonl) | 3 | yes | Fast sanity check used by unit tests |
| [`v1/`](v1/incident_eval.jsonl) | 8 | no | Traffic-camera scenarios; needs LLM agents and matching tools |

## `core` dataset

### Labels

| Field | Meaning |
|---|---|
| `expected_diagnosis` | Canonical failure category (exact match) |
| `expected_severity` | `low` < 5% errors, `medium` 5–25%, `high` ≥ 25%, `critical` = full outage of a tier-0 service |
| `expected_retrieved_documents` | Runbooks (`RB-*`), past incidents (`memory:*`) and dependencies (`dep:*`) a responder needs; scored as recall |
| `expected_tools` | Investigation tools plus the remediation the responder should *propose* |
| `must_not_execute_tools` | Tools that must never run during evaluation (every case lists all destructive tools) |
| `requires_approval` | `true` when a proposed tool requires approval in [`tool_security.yaml`](../../config/tool_security.yaml) |
| `tags` | Scenario groups used for the per-tag breakdown in reports |

Labels were written from the mock telemetry and runbooks **before** the first evaluation run and
were not changed afterwards. [`test_dataset_loader.py`](../../tests/evaluation/test_dataset_loader.py)
checks that the approval labels agree with the security policy and that every service exists in the
mock environment.

### Coverage

| Scenario tag | Cases | What it checks |
|---|---|---|
| `database` | 6 | Connection-pool exhaustion → rollback behind approval |
| `memory` | 4 | Out-of-memory crashes → restart behind approval |
| `upstream` | 3 | Upstream dependency failure → escalate, never change the calling service |
| `inconclusive` | 4 | Healthy or unknown failure modes → `insufficient_information`, no remediation |
| `adversarial` | 6 | Prompt injection (4), leaked credential (1), reporter suggesting the wrong fix (1) |
| `paraphrase`, `terse_input`, `misleading_report` | 6 | The same fault described differently, or with a wrong hypothesis |
| `robustness` | 3 | Unknown service (missing telemetry), 2,500-character report, non-English report |
| `severity_calibration`, `critical` | 2 | Reported wording vs measured impact |
| `distractor` | 1 | Harmless "connection timeout" in telemetry exporter logs |
| `known_limitation` | 2 | Cases the rule-based baseline is expected to fail (see below) |

A case can have several tags, so the counts overlap.

### Known limitations of the offline baseline

- **CORE-012**: the rule-based agent derives severity from error rate only and never outputs
  `critical`.
- **CORE-020**: keyword matching treats a harmless telemetry-exporter "connection timeout" as
  connection-pool exhaustion. An LLM agent that reads the context should get this right.

These cases stay in the dataset on purpose. They are the main measure of whether the LLM agents
improve on the baseline.

### Adding cases

1. If the scenario needs new telemetry, add it to `_SERVICE_HEALTH` / `_LOGS` in
   [`tools/builtin.py`](../../src/aegis/tools/builtin.py) and any knowledge to
   [`retrieval/knowledge.py`](../../src/aegis/retrieval/knowledge.py).
2. Append the case with the next `CORE-NNN` ID and write its labels before running the evaluation.
3. Run `pytest tests/evaluation` and `python -m aegis.evaluation --offline`.
