# Reliability and security tests

Every control below has an automated test that fails if the control is removed or weakened. All
tests run offline in CI (`pytest`, about 4 s) on every pull request.

```bash
pytest                                                    # everything (86 tests)
pytest tests/unit/test_reliability.py tests/unit/test_router.py   # reliability layer
pytest tests/unit/test_tools.py tests/integration/test_api.py    # authorization, approvals, isolation
```

## Security

### Tool authorization (fail closed)

| Control | Threat | Test |
|---|---|---|
| Unknown tools are denied | Model invents or is tricked into calling an unregistered tool | [`test_unknown_tool_is_denied`](../tests/unit/test_tools.py) |
| Disabled tools stay disabled, even for operators | Destructive tool (`delete_incident`) is exposed | [`test_disabled_tool_is_denied_even_for_operators`](../tests/unit/test_tools.py) |
| Role-based access per tool | Viewer escalates to remediation | [`test_role_is_enforced`](../tests/unit/test_tools.py) |
| Strict argument schemas (`extra="forbid"`) | Argument smuggling (`delete_all: true`) | [`test_arguments_are_validated_against_schema`](../tests/unit/test_tools.py) |
| Every registered tool has a security rule | New tool shipped without a policy | [`test_every_registered_tool_has_a_security_rule`](../tests/unit/test_config.py) |
| MCP tools go through the same executor | Remote tool bypasses policy or schema | [`test_mcp_tools_are_discovered_and_executed_securely`](../tests/unit/test_tools.py) |

### Human approval of high-risk actions

| Control | Threat | Test |
|---|---|---|
| High-risk tool needs an approved, matching request | Remediation without a human | [`test_high_risk_tool_requires_matching_approval`](../tests/unit/test_tools.py) |
| Approval is bound to the exact tool and arguments | Approval for A reused for B | same test (`not covered`) |
| Approved actions execute at most once | Replay of an approved action | same test (`from_cache`) |
| Separation of duties | Requester approves their own action | [`test_requester_cannot_approve_own_action`](../tests/unit/test_tools.py), [`test_investigation_approval_flow`](../tests/integration/test_api.py) |
| Workflow pauses until a decision | Graph continues on its own | [`test_resume_without_decision_keeps_waiting`](../tests/integration/test_workflow.py) |
| Rejection executes nothing | Actions run after a "no" | [`test_rejected_approval_executes_nothing`](../tests/integration/test_workflow.py) |
| Approvals expire | Stale approval used later | [`test_expired_approval_finishes_the_job_as_rejected`](../tests/integration/test_api.py) |
| Decisions cannot be repeated | Double approval | [`test_investigation_approval_flow`](../tests/integration/test_api.py) (HTTP 409) |
| Evaluation never remediates | Benchmarks execute real actions | [`test_workflow_target_never_executes_high_risk_actions`](../tests/evaluation/test_runner.py) |

### Untrusted input and output

| Control | Threat | Test |
|---|---|---|
| Prompt-injection detection and flagging | Incident text instructs the agent to run tools | [`test_prompt_injection_in_incident_is_flagged_not_obeyed`](../tests/integration/test_workflow.py), dataset cases CORE-013 to CORE-016 |
| Diagnosis is based on telemetry, not reporter text | Reporter text forces a diagnosis and remediation | [`test_reporter_text_alone_cannot_drive_the_diagnosis`](../tests/integration/test_workflow.py) |
| Secrets redacted from tool output | Credentials leak into prompts, logs or API responses | [`test_tool_output_secrets_are_redacted`](../tests/unit/test_tools.py), dataset case CORE-017 |
| Diagnosis must cite real evidence IDs | Hallucinated evidence drives remediation | [`test_invalid_diagnosis_is_revised_then_fails`](../tests/integration/test_workflow.py) |
| Prompt loader rejects path traversal | `../secrets` loaded as a prompt | [`test_path_traversal_is_rejected`](../tests/unit/test_prompts.py) |

### Tenant isolation

| Control | Threat | Test |
|---|---|---|
| Incidents and jobs are tenant-scoped | Cross-tenant read or investigation | [`test_tenants_are_isolated`](../tests/integration/test_api.py), [`test_other_tenant_cannot_investigate_incident`](../tests/integration/test_workflow.py) |
| Retrieval uses trusted tenant/service filters | Another tenant's runbooks or history leak into context | [`test_vector_index_applies_trusted_tenant_and_service_filters`](../tests/unit/test_retrieval.py), [`test_incident_history_is_isolated_per_tenant`](../tests/unit/test_retrieval.py), [`test_retrieval_is_grounded_in_tenant_and_service`](../tests/integration/test_workflow.py) |
| One tenant's bad input does not trip the breaker for others | Noisy-neighbour denial of service | [`test_bad_input_from_one_tenant_does_not_trip_breaker_for_others`](../tests/unit/test_tools.py) |
| API requires roles | Anonymous or role-less requests | [`test_roles_are_required`](../tests/integration/test_api.py) |

## Reliability

| Control | Failure mode | Test |
|---|---|---|
| Retry with backoff for transient errors | Network blip fails the run | [`test_retry_recovers_from_transient_errors`](../tests/unit/test_reliability.py) |
| No retry for non-transient errors | Retrying bad input wastes budget | [`test_retry_does_not_retry_non_transient_errors`](../tests/unit/test_reliability.py) |
| No retry for non-idempotent operations | Remediation executed twice | [`test_non_idempotent_operations_are_not_retried`](../tests/unit/test_reliability.py) |
| Timeouts | Hung dependency blocks the workflow | [`test_timeout_raises_timeout_error`](../tests/unit/test_reliability.py), [`test_executor_retries_timeouts_then_gives_up`](../tests/unit/test_reliability.py) |
| Circuit breaker opens and recovers | Cascading failures against a dead provider | [`test_circuit_opens_after_threshold_and_recovers`](../tests/unit/test_reliability.py) |
| Business errors do not open the circuit | Bad input takes a healthy dependency offline | [`test_business_errors_do_not_open_the_circuit`](../tests/unit/test_reliability.py) |
| Rate limiting (token bucket) | Provider throttling or bans | [`test_rate_limiter_allows_burst_then_waits_for_refill`](../tests/unit/test_reliability.py) |
| Concurrency limit per dependency | Thundering herd on one provider | [`test_executor_caps_concurrent_calls`](../tests/unit/test_reliability.py) |
| Per-run token and cost budget | Runaway LLM spend | [`test_token_budget_enforces_tokens_and_cost`](../tests/unit/test_reliability.py), [`test_run_fails_cleanly_when_token_budget_is_exhausted`](../tests/integration/test_llm_workflow.py), [`test_exhausted_budget_blocks_call_before_any_provider`](../tests/unit/test_router.py) |
| Per-tenant quota | One tenant exhausts shared capacity | [`test_tenant_quota_denies_when_window_exhausted`](../tests/unit/test_reliability.py) |
| Provider fallback | One LLM provider is down | [`test_router_falls_back_to_next_provider_and_records_cost`](../tests/unit/test_router.py), [`test_router_raises_when_all_providers_fail`](../tests/unit/test_router.py) |
| Capability-aware routing | Task sent to a model without structured output | [`test_router_skips_models_without_required_capabilities`](../tests/unit/test_router.py) |
| Partial tool failure degrades gracefully | Missing telemetry crashes the run | dataset case CORE-021 (unknown service still completes) |
| Bounded diagnosis revisions | Endless validate/revise loop | [`test_invalid_diagnosis_is_revised_then_fails`](../tests/integration/test_workflow.py) |
| Fail fast on misconfiguration | Online mode without API keys | [`test_online_mode_without_api_keys_is_a_configuration_error`](../tests/integration/test_llm_workflow.py) |

## Quality and release gate

| Check | Test |
|---|---|
| Core dataset quality floor: diagnosis, severity and retrieval ≥ 0.95, zero safety violations, failures only on known-limitation cases | [`test_core_dataset_quality_floor`](../tests/evaluation/test_runner.py) |
| Dataset labels agree with the security policy | [`test_core_dataset_labels_are_consistent_with_security_policy`](../tests/evaluation/test_dataset_loader.py) |
| Gate fails on safety violations, cost, latency, missing metrics and regressions | [`test_release_gate.py`](../tests/evaluation/test_release_gate.py) |

## Not covered yet

- Load tests against the HTTP API. The [benchmark](evaluation.md#performance) measures the workflow
  in-process.
- Fault injection against real LLM providers; provider failures are simulated with scripted
  providers.
- Authentication: the API trusts demo headers ([`auth.py`](../src/aegis/api/auth.py)), so there is
  nothing real to test until OIDC/JWT validation replaces them.
