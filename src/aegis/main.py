"""Command-line entry point: aegis [INCIDENT_ID] [--offline]"""

import argparse
import asyncio
import json
import os
from time import time

from dotenv import load_dotenv

from aegis.agents.diagnosis import RuleBasedDiagnosisAgent
from aegis.agents.investigation import InvestigationAgent
from aegis.agents.llm_diagnosis import LLMDiagnosisAgent
from aegis.agents.models import DiagnosisReport
from aegis.agents.planning import PlanningAgent
from aegis.graph.multi_agent_workflow import Diagnoser, MultiAgentWorkflow
from aegis.observability.otel_setup import configure_metrics, configure_tracing
from aegis.observability.metrics import AegisMetrics
from aegis.tenancy.budget import TenantQuotaService
from aegis.tenancy.policy import TenantToolPolicy
from aegis.tools.registry import create_default_registry
from aegis.memory.incident_memory import IncidentMemoryStore

from aegis.graph.memory_nodes import MemoryNodes

from aegis.retrieval.planner import RetrievalPlanner, RuleBasedRetrievalPlanner
from aegis.retrieval.executor import RetrievalExecutor
from aegis.retrieval.evaluator import RetrievalEvaluator
from aegis.tools.runbook_tools import search_runbooks
from aegis.tools.secure_executor import SecureToolExecutor
from aegis.reliability.concurrency import (
    LLMConcurrencyLimiter,
)
from aegis.reliability.rate_limiter import (
    AsyncRateLimiter,
)
from aegis.reliability.llm_client import (
    ReliableLLMClient,
)
from aegis.reliability.token_budget import TokenBudget

from langchain_openai import ChatOpenAI



DEFAULT_MODEL = "gpt-4.1-mini"


# def build_workflow(*, offline: bool = False) -> MultiAgentWorkflow:

#     if offline:
#         diagnosis_agent = RuleBasedDiagnosisAgent()
#         retrieval_planner = RuleBasedRetrievalPlanner()
#     else:
#         diagnosis_agent = LLMDiagnosisAgent(
#             model=os.getenv("AEGIS_CHAT_MODEL", DEFAULT_MODEL)
#         )

#         retrieval_planner = RetrievalPlanner(
#             model=os.getenv("AEGIS_CHAT_MODEL", DEFAULT_MODEL)
#         )

#         raw_llm = ChatOpenAI(
#             model=os.getenv("AEGIS_CHAT_MODEL", DEFAULT_MODEL),
#             temperature=0,
#         )

#         structured_llm = raw_llm.with_structured_output(
#             DiagnosisReport,
#             include_raw=True,
#         )

#         llm_client = ReliableLLMClient(
#             llm=structured_llm,
#             concurrency_limiter=LLMConcurrencyLimiter(
#                 max_concurrent=5
#             ),
#             rate_limiter=AsyncRateLimiter(
#                 requests_per_minute=50
#             ),
#         )

#         diagnosis_agent = LLMDiagnosisAgent(
#             llm_client=llm_client,
#             token_budget_factory=lambda: TokenBudget(
#                 max_tokens=20_000
#             ),
#         )
#         diagnosis_breaker = AsyncCircuitBreaker(
#             failure_threshold=3,
#             recovery_timeout=30,
#         )

#         diagnosis_client = ReliableLLMClient(
#             llm=structured_llm,
#             concurrency_limiter=shared_concurrency_limiter,
#             rate_limiter=shared_rate_limiter,
#             breaker=diagnosis_breaker,
#         )



#     memory_store = IncidentMemoryStore(
#         db_path="aegis_memory.db"
#     )

#     memory_nodes = MemoryNodes(
#         memory_store=memory_store
#     )

#     retrieval_executor = RetrievalExecutor(
#         search_runbooks=search_runbooks,
#         memory_store=memory_store
#     )

#     retrieval_evaluator = RetrievalEvaluator()

#     registry = create_default_registry()

#     secure_executor = SecureToolExecutor(
#         registry=registry,
#         security_policy=security_policy,
#         argument_validator=argument_validator,
#         approval_service=approval_service,
#     )

#     return MultiAgentWorkflow(
#         # Inject secure_executor into the component
#         # responsible for executing agent tool calls.
#         investigation_agent=InvestigationAgent(
#             create_default_registry()
#         ),
#         diagnosis_agent=diagnosis_agent,
#         planning_agent=PlanningAgent(),
#         memory_nodes=memory_nodes,
#         retrieval_planner=retrieval_planner,
#         retrieval_executor=retrieval_executor,
#         retrieval_evaluator=retrieval_evaluator,
#     )

def build_workflow(
    *,
    offline: bool = False,
) -> MultiAgentWorkflow:

    # --------------------------------------------------
    # 1. Shared infrastructure
    # --------------------------------------------------

    registry = create_default_registry()

    memory_store = IncidentMemoryStore(
        db_path="aegis_memory.db"
    )

    memory_nodes = MemoryNodes(
        memory_store=memory_store
    )

    retrieval_executor = RetrievalExecutor(
        search_runbooks=search_runbooks,
        memory_store=memory_store,
    )

    retrieval_evaluator = RetrievalEvaluator()

    # --------------------------------------------------
    # 1a. Tenant tool policy
    # --------------------------------------------------    
    tenant_tool_policy = TenantToolPolicy()

    # --------------------------------------------------
    # 2. Agents
    # --------------------------------------------------

    if offline:

        # No OpenAI API calls.
        diagnosis_agent = RuleBasedDiagnosisAgent()
        retrieval_planner = RuleBasedRetrievalPlanner()

    else:

        model_name = os.getenv(
            "AEGIS_CHAT_MODEL",
            DEFAULT_MODEL,
        )

        # Create shared provider limiters ONCE.
        shared_concurrency_limiter = (
            LLMConcurrencyLimiter(max_concurrent=5)
        )

        shared_rate_limiter = AsyncRateLimiter(
            requests_per_minute=50
        )

        # Create the diagnosis model.
        raw_llm = ChatOpenAI(
            model=model_name,
            temperature=0,
        )

        structured_llm = raw_llm.with_structured_output(
            DiagnosisReport,
            include_raw=True,
        )

        # Separate circuit breaker for diagnosis.
        diagnosis_breaker = AsyncCircuitBreaker(
            failure_threshold=3,
            recovery_timeout=30,
        )

        # One reliable client for diagnosis.
        diagnosis_client = ReliableLLMClient(
            llm=structured_llm,
            concurrency_limiter=shared_concurrency_limiter,
            rate_limiter=shared_rate_limiter,
            breaker=diagnosis_breaker,
        )

        # Create diagnosis agent.
        quota_service = TenantQuotaService()
        diagnosis_agent = LLMDiagnosisAgent(
            llm_client=diagnosis_client,
            token_budget_factory=lambda: TokenBudget(
                max_tokens=20_000
            ),
            quota_service=quota_service,
        )

        # Retrieval planner.
        retrieval_planner = RetrievalPlanner(
            model=model_name
        )

    # --------------------------------------------------
    # 3. Security
    # --------------------------------------------------

    secure_executor = SecureToolExecutor(
        registry=registry,
        security_policy=security_policy,
        argument_validator=argument_validator,
        tenant_tool_policy=tenant_tool_policy,
        approval_service=approval_service,
        tenant_tool_policy=tenant_tool_policy,
    )

    # --------------------------------------------------
    # 4. Workflow
    # --------------------------------------------------

    return MultiAgentWorkflow(
        investigation_agent=InvestigationAgent(
            registry
        ),
        diagnosis_agent=diagnosis_agent,
        planning_agent=PlanningAgent(),
        memory_nodes=memory_nodes,
        retrieval_planner=retrieval_planner,
        retrieval_executor=retrieval_executor,
        retrieval_evaluator=retrieval_evaluator,
        secure_executor=secure_executor,
    )

async def async_main(argv=None):

# Configure OpenTelemetry tracing for the workflow execution.
    configure_tracing()
    configure_metrics()
     # observability metrics
    aegis_metrics = AegisMetrics()
    
    aegis_metrics.workflow_started.add(
        1,
        attributes={
            "workflow": "incident_response",
        },
    )
    aegis_metrics.workflow_completed.add(
        1,
        attributes={
            "workflow": "incident_response",
            "status": "success",
        },
    )
    aegis_metrics.workflow_failed.add(
        1,
        attributes={
            "workflow": "incident_response",
            "status": "failed",
        },
    )
    
    parser = argparse.ArgumentParser()

    parser.add_argument(
        "incident_id",
        nargs="?",
        default="INC-4821",
    )

    parser.add_argument(
        "--offline",
        action="store_true",
    )

    args = parser.parse_args(argv)

    load_dotenv()

    workflow = build_workflow(
        offline=args.offline
    )

    start_time = time.perf_counter()

    result = await workflow.arun(args.incident_id)

    duration = time.perf_counter() - start_time

    aegis_metrics.workflow_duration.record(
        duration,
        attributes={
            "workflow": "incident_response",
        },
    )

    print(f"Workflow status: {result['status']}")

    print("\nDiagnosis:")
    print(json.dumps(result.get("diagnosis"), indent=2))

    print("\nRemediation plan:")
    print(json.dumps(result.get("remediation_plan"), indent=2))


if __name__ == "__main__":
    asyncio.run(async_main())
    

# def main(argv: list[str] | None = None) -> None:
#     parser = argparse.ArgumentParser(
#         description="Run the Aegis multi-agent incident workflow."
#     )
#     parser.add_argument("incident_id", nargs="?", default="INC-4821")
#     parser.add_argument(
#         "--offline",
#         action="store_true",
#         help="Use the rule-based diagnosis agent (no OpenAI API calls).",
#     )
#     args = parser.parse_args(argv)

#     load_dotenv()

#     result = build_workflow(offline=args.offline).run(args.incident_id)

#     print(f"Workflow status: {result['status']}")
#     print("\nDiagnosis:")
#     print(json.dumps(result.get("diagnosis"), indent=2))
#     print("\nRemediation plan:")
#     print(json.dumps(result.get("remediation_plan"), indent=2))


# if __name__ == "__main__":
#     main()
