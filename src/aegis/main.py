"""Command-line entry point: aegis [INCIDENT_ID] [--offline]"""

import argparse
import json
import os

from dotenv import load_dotenv

from aegis.agents.diagnosis import RuleBasedDiagnosisAgent
from aegis.agents.investigation import InvestigationAgent
from aegis.agents.llm_diagnosis import LLMDiagnosisAgent
from aegis.agents.planning import PlanningAgent
from aegis.graph.multi_agent_workflow import Diagnoser, MultiAgentWorkflow
from aegis.tools.registry import create_default_registry
from aegis.memory.incident_memory import IncidentMemoryStore

from aegis.graph.memory_nodes import MemoryNodes

from aegis.retrieval.planner import RetrievalPlanner, RuleBasedRetrievalPlanner
from aegis.retrieval.executor import RetrievalExecutor
from aegis.retrieval.evaluator import RetrievalEvaluator
from aegis.tools.runbook_tools import search_runbooks



DEFAULT_MODEL = "gpt-4.1-mini"


def build_workflow(*, offline: bool = False) -> MultiAgentWorkflow:

    if offline:
        diagnosis_agent = RuleBasedDiagnosisAgent()
        retrieval_planner = RuleBasedRetrievalPlanner()
    else:
        diagnosis_agent = LLMDiagnosisAgent(
            model=os.getenv("AEGIS_CHAT_MODEL", DEFAULT_MODEL)
        )

        retrieval_planner = RetrievalPlanner(
            model=os.getenv("AEGIS_CHAT_MODEL", DEFAULT_MODEL)
        )

    memory_store = IncidentMemoryStore(
        db_path="aegis_memory.db"
    )

    memory_nodes = MemoryNodes(
        memory_store=memory_store
    )

    retrieval_executor = RetrievalExecutor(
        search_runbooks=search_runbooks,
        memory_store=memory_store
    )

    retrieval_evaluator = RetrievalEvaluator()

    return MultiAgentWorkflow(
        investigation_agent=InvestigationAgent(
            create_default_registry()
        ),
        diagnosis_agent=diagnosis_agent,
        planning_agent=PlanningAgent(),
        memory_nodes=memory_nodes,
        retrieval_planner=retrieval_planner,
        retrieval_executor=retrieval_executor,
        retrieval_evaluator=retrieval_evaluator,
    )

def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(
        description="Run the Aegis multi-agent incident workflow."
    )
    parser.add_argument("incident_id", nargs="?", default="INC-4821")
    parser.add_argument(
        "--offline",
        action="store_true",
        help="Use the rule-based diagnosis agent (no OpenAI API calls).",
    )
    args = parser.parse_args(argv)

    load_dotenv()

    result = build_workflow(offline=args.offline).run(args.incident_id)

    print(f"Workflow status: {result['status']}")
    print("\nDiagnosis:")
    print(json.dumps(result.get("diagnosis"), indent=2))
    print("\nRemediation plan:")
    print(json.dumps(result.get("remediation_plan"), indent=2))


if __name__ == "__main__":
    main()
