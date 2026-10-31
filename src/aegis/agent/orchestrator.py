from pydantic import BaseModel

from src.aegis.agents.investigation import InvestigationAgent
from src.aegis.agents.diagnosis import DiagnosisAgent
from src.aegis.agents.planning import PlanningAgent


class AegisAnalysisResult(BaseModel):
    investigation: dict
    diagnosis: dict
    remediation_plan: dict


class AegisOrchestrator:

    def __init__(
        self,
        investigation_agent: InvestigationAgent,
        diagnosis_agent: DiagnosisAgent,
        planning_agent: PlanningAgent,
    ):
        self.investigation_agent = investigation_agent
        self.diagnosis_agent = diagnosis_agent
        self.planning_agent = planning_agent

    def analyze(
        self,
        incident_id: str,
    ) -> AegisAnalysisResult:

        # Step 1: Gather technical evidence.
        investigation = (
            self.investigation_agent.investigate(
                incident_id
            )
        )

        # Step 2: Analyze the evidence.
        diagnosis = self.diagnosis_agent.diagnose(
            investigation
        )

        # Step 3: Propose remediation.
        plan = self.planning_agent.create_plan(
            diagnosis
        )

        return AegisAnalysisResult(
            investigation=investigation.model_dump(),
            diagnosis=diagnosis.model_dump(),
            remediation_plan=plan.model_dump(),
        )