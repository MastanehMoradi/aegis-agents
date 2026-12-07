"""Specialised agents that communicate through typed reports.

InvestigationReport -> RetrievalPlan -> DiagnosisReport -> ProposedPlan
"""

from aegis.agents.diagnosis import LLMDiagnosisAgent, RuleBasedDiagnosisAgent, validate_diagnosis
from aegis.agents.investigation import InvestigationAgent
from aegis.agents.planning import LLMPlanningAgent, RuleBasedPlanningAgent
from aegis.agents.retrieval import LLMRetrievalAgent, RuleBasedRetrievalAgent

__all__ = [
    "InvestigationAgent",
    "LLMDiagnosisAgent",
    "LLMPlanningAgent",
    "LLMRetrievalAgent",
    "RuleBasedDiagnosisAgent",
    "RuleBasedPlanningAgent",
    "RuleBasedRetrievalAgent",
    "validate_diagnosis",
]
