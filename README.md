# Aegis Agent – Multi-Agent Workflow

A LangGraph workflow in which specialised agents investigate an incident,
diagnose it, and propose (but never execute) remediation.

```mermaid
flowchart LR
  START --> investigate --> diagnose
  diagnose -- inconclusive --> finish
  diagnose -- probable / confirmed --> plan --> finish --> END
```

| Agent | Input | Output |
|---|---|---|
| `InvestigationAgent` | incident ID | `InvestigationReport` (evidence with IDs) |
| `LLMDiagnosisAgent` / `RuleBasedDiagnosisAgent` | `InvestigationReport` | `DiagnosisReport` |
| `PlanningAgent` | `DiagnosisReport` + `InvestigationReport` | `RemediationPlan` |

Final `status`: `needs_more_investigation`, `awaiting_approval`, or `completed`.

## Setup

```bash
python -m venv .venv
.venv\Scripts\activate
python -m pip install -e ".[dev]"
```

Create `.env` with `OPENAI_API_KEY=...` (optional: `AEGIS_CHAT_MODEL`).

## Run

```bash
aegis INC-4821             # LLM diagnosis
aegis INC-4821 --offline   # rule-based diagnosis, no API calls
python -m pytest
```

## Layout

```text
src/aegis/
  main.py                      CLI, wires agents into the workflow
  graph/multi_agent_workflow.py MultiAgentWorkflow (LangGraph)
  graph/state.py               MultiAgentState
  agents/                      Agents and their report models
  tools/                       Tool registry and mock incident/monitoring tools
  security/policy.py           Risk-based tool policy
```
