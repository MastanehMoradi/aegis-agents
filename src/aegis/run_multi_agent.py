from dotenv import load_dotenv

from aegis.graph.multi_agent_workflow import (
    MultiAgentWorkflow,
)

from aegis.agents.investigation import InvestigationAgent
from aegis.agents.llm_diagnosis import LLMDiagnosisAgent
from aegis.agents.planning import PlanningAgent

from aegis.tools.registry import ToolRegistry


load_dotenv()


def main():

    registry = build_existing_registry()

    investigation_agent = InvestigationAgent(registry)

    diagnosis_agent = LLMDiagnosisAgent()

    planning_agent = PlanningAgent()

    workflow = MultiAgentWorkflow(
        investigation_agent=investigation_agent,
        diagnosis_agent=diagnosis_agent,
        planning_agent=planning_agent,
    )

    result = workflow.run("INC-4821")

    print("\nWorkflow status:")
    print(result["status"])

    print("\nDiagnosis:")
    print(result.get("diagnosis"))

    print("\nRemediation plan:")
    print(result.get("remediation_plan"))


if __name__ == "__main__":
    main()