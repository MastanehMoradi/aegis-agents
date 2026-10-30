import os

from dotenv import load_dotenv
from openai import OpenAI
import logging

from src.aegis.agent.runtime import AgentRuntime
from src.aegis.tools.registry import create_default_registry


from src.aegis.memory.repository import (
    IncidentMemoryRepository,
)
from src.aegis.memory.service import IncidentMemoryService
from src.aegis.tools.runbook_search import (
    create_runbook_search_service,
)
from src.aegis.tools.registry import create_default_registry

from src.aegis.memory.repository import (
    IncidentMemoryRepository,
)
from src.aegis.tools.incident_memory_search import (
    create_incident_memory_search,
)

from src.aegis.agent.trace import new_trace_id
from src.aegis.observability import log_event



def create_client() -> OpenAI:
    load_dotenv()

    api_key = os.getenv("OPENAI_API_KEY")

    if not api_key:
        raise RuntimeError(
            "OPENAI_API_KEY is not configured."
        )

    return OpenAI(api_key=api_key)


def main() -> None:

    logging.basicConfig(
    level=logging.INFO,
    format="%(message)s",
    )

   

    client = create_client()

    runbook_search = create_runbook_search_service(client)

   
        
    memory_repository = IncidentMemoryRepository()
    memory_service = IncidentMemoryService(memory_repository)

    incident_memory_search = create_incident_memory_search(
    memory_repository
    )

    
    registry = create_default_registry(
        runbook_search=runbook_search,
        incident_memory_search=incident_memory_search,
    )

    agent = AgentRuntime(
        client=client,
        registry=registry,
    )

    historical_incidents = (
        memory_service.retrieve_for_service("payment-service")
    )

    trace_id = new_trace_id()

    log_event(
        "investigation_started",
        trace_id=trace_id,
        incident_id="INC-4821",
    )

    memory_context = "\n".join(
        (
            f"Incident: {item.incident_id}\n"
            f"Symptoms: {item.symptoms}\n"
            f"Evidence: {item.evidence}\n"
            f"Suspected cause: {item.suspected_root_cause}\n"
            f"Resolution: {item.resolution}\n"
            f"Outcome: {item.outcome}"
        )
        for item in historical_incidents
    )

    goal = f"""

   Investigate incident INC-4821.

    1. Retrieve the incident details and current service health.
    2. Search logs and metrics for additional evidence.
    3. Search the relevant runbooks for diagnostic guidance.
    4. Search historical incidents for the same service.
    5. Produce an evidence-based report.

    Separate observed facts, documented guidance, historical evidence,
    hypotheses, and unknowns.

    Do not perform remediation.


    # Investigate incident INC-4821.

    # Use current monitoring and logs to investigate the incident.
    # Historical incidents are supporting evidence only; verify
    # their relevance against current observations.

    # Historical incident context:
    # {memory_context}

    # Determine the affected service, its current health,
    # the likely root cause, and your recommended next step.
    # Do not invent information.
    """

    result = agent.run(goal, "INC-4821")
    print(result)


if __name__ == "__main__":
    main()