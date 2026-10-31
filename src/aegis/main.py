
from src.aegis.agents.investigation import InvestigationAgent
from src.aegis.agents.diagnosis import DiagnosisAgent
from src.aegis.agents.planning import PlanningAgent
from src.aegis.agent.orchestrator import AegisOrchestrator
from src.aegis.tool_registry import tool_registry

def main() -> None:
    investigation_agent = InvestigationAgent(tool_registry)

    diagnosis_agent = DiagnosisAgent()

    planning_agent = PlanningAgent()

    orchestrator = AegisOrchestrator(
        investigation_agent=investigation_agent,
        diagnosis_agent=diagnosis_agent,
        planning_agent=planning_agent,
    )

    result = orchestrator.analyze("INC-4821")

    print(result.model_dump_json(indent=2))

if __name__ == "__main__":
    main()