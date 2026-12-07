"""Retrieval agent: decides what knowledge to retrieve for an investigation."""

from aegis.agents.base import untrusted_block
from aegis.agents.models import InvestigationReport
from aegis.llm.errors import InvalidModelOutputError
from aegis.llm.router import ModelRouter
from aegis.llm.schemas import LLMCallContext, TaskType
from aegis.retrieval.models import RetrievalEvaluation, RetrievalPlan, RetrievalQuery


class LLMRetrievalAgent:

    def __init__(self, router: ModelRouter, system_prompt: str):
        self.router = router
        self.system_prompt = system_prompt

    async def plan(
        self,
        investigation: InvestigationReport,
        *,
        previous: RetrievalEvaluation | None,
        llm: LLMCallContext,
    ) -> RetrievalPlan:
        content = untrusted_block("current_investigation", investigation.model_dump_json(indent=2))
        if previous is not None:
            content += (
                "\n\nThe previous retrieval was insufficient: "
                + " ".join(previous.reasons)
                + "\nPropose broader or different queries."
            )

        response = await self.router.generate(
            TaskType.RETRIEVAL_PLANNING,
            [("system", self.system_prompt), ("human", content)],
            response_schema=RetrievalPlan,
            context=llm,
        )

        if not isinstance(response.content, RetrievalPlan):
            raise InvalidModelOutputError("Retrieval model returned no structured plan")

        return response.content


class RuleBasedRetrievalAgent:

    async def plan(
        self,
        investigation: InvestigationReport,
        *,
        previous: RetrievalEvaluation | None,
        llm: LLMCallContext,
    ) -> RetrievalPlan:
        service = investigation.service_name
        observations = [
            item.observed_value
            for item in investigation.evidence
            if item.source in {"logs", "incident"} and item.observed_value
        ]
        symptoms = " ".join(observations)

        if previous is not None:
            # Broaden on retry: search on the reported incident description only.
            symptoms = next(
                (item.observed_value for item in investigation.evidence if item.source == "incident"),
                "",
            )

        symptoms = symptoms.strip()[:280]
        if len(symptoms) < 3:
            symptoms = f"{service} incident"

        return RetrievalPlan(
            needs_retrieval=True,
            queries=[
                RetrievalQuery(
                    query=symptoms,
                    sources=["runbooks", "incident_history", "service_graph"],
                    purpose="Find guidance, similar past incidents and implicated dependencies",
                ),
            ],
            rationale="Rule-based plan derived from current evidence.",
        )
