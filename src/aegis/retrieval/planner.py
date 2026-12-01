from aegis.llm.router import LLMRouter
from aegis.llm.schemas import TaskType
from aegis.reliability.token_budget import TokenBudget
from aegis.retrieval.models import RetrievalPlan, RetrievalQuery



SYSTEM_PROMPT = """
You are a retrieval planning agent for an incident
investigation platform.

Your responsibility is to decide what additional
knowledge is needed to investigate an incident.

You can retrieve information from:

1. runbooks:
   Operational procedures and troubleshooting guides.

2. incident_memory:
   Previously resolved incidents and their verified outcomes.

Rules:

- Use current investigation evidence to generate queries.
- Never invent incident facts.
- Prefer targeted queries over broad searches.
- Use runbooks for operational procedures.
- Use incident_memory for historical comparisons.
- You can request both sources.
- Generate at most 3 retrieval queries.
- Do not request retrieval if existing information is sufficient.
- You only PLAN retrieval. You never execute tools.
"""


class RetrievalPlanner:

    def __init__(
        self,
        llm_router: LLMRouter,
        token_budget: TokenBudget | None = None,
    ):
        self.llm_router = llm_router
        self.token_budget = token_budget

    async def create_plan(
        self,
        incident: dict,
        investigation: dict
    ) -> RetrievalPlan:

        messages = [
            ("system", SYSTEM_PROMPT),
            (
                "human",
                f"""
                Incident:
                {incident}

                Current investigation:
                {investigation}

                Create a retrieval plan.
                """
            ),
        ]

        response = await self.llm_router.ainvoke(
            messages,
            task=TaskType.RETRIEVAL_PLANNING,
            budget=self.token_budget,
            response_schema=RetrievalPlan,
        )

        if response.parsing_error is not None:
            raise ValueError(
                f"Invalid retrieval plan: {response.parsing_error}"
            )

        return response.content


class RuleBasedRetrievalPlanner:

    def create_plan(
        self,
        incident: dict,
        investigation: dict,
    ) -> RetrievalPlan:

        service_name = investigation["service_name"]

        queries = []

        # Search runbooks using the service name.
        queries.append(
            RetrievalQuery(
                query=f"{service_name} troubleshooting",
                source="runbooks",
                purpose="Find relevant troubleshooting procedures",
                service_name=service_name,
                top_k=5,
            )
        )

        # Extract symptoms from investigation evidence.
        evidence = investigation.get("evidence", [])

        symptoms = [
            item["description"]
            for item in evidence
            if item.get("description")
        ]

        if symptoms:
            queries.append(
                RetrievalQuery(
                    query=symptoms[0],
                    source="incident_memory",
                    purpose="Find similar historical incidents",
                    service_name=service_name,
                    top_k=3,
                )
            )

        return RetrievalPlan(
            needs_retrieval=True,
            queries=queries,
            rationale=(
                "Rule-based retrieval using service name "
                "and investigation evidence."
            ),
        )