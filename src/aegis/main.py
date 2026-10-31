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

DEFAULT_MODEL = "gpt-4.1-mini"


def build_workflow(*, offline: bool = False) -> MultiAgentWorkflow:
    diagnosis_agent: Diagnoser

    if offline:
        diagnosis_agent = RuleBasedDiagnosisAgent()
    else:
        diagnosis_agent = LLMDiagnosisAgent(
            model=os.getenv("AEGIS_CHAT_MODEL", DEFAULT_MODEL)
        )

    return MultiAgentWorkflow(
        investigation_agent=InvestigationAgent(create_default_registry()),
        diagnosis_agent=diagnosis_agent,
        planning_agent=PlanningAgent(),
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
