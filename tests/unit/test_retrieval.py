from aegis.memory.models import IncidentMemory
from aegis.memory.store import IncidentMemoryStore
from aegis.observability.telemetry import Telemetry
from aegis.retrieval.evaluator import RetrievalEvaluator
from aegis.retrieval.models import RetrievalFilters, RetrievalPlan, RetrievalQuery, RetrievedItem
from aegis.retrieval.ranking import reciprocal_rank_fusion
from aegis.retrieval.sources import Document, IncidentHistorySource, VectorIndex
from aegis.retrieval.system import RetrievalSystem

FILTERS = RetrievalFilters(tenant_id="tenant-a", service_name="payment-service")


def item(item_id, score, service="payment-service"):
    return RetrievedItem(
        item_id=item_id,
        source="runbooks",
        title=item_id,
        content="text",
        service_name=service,
        relevance_score=score,
    )


def test_vector_index_applies_trusted_tenant_and_service_filters():
    index = VectorIndex(
        [
            Document("global", "Connection pool exhausted", "database pool timeout"),
            Document("other-service", "Connection pool", "pool timeout", service_name="user-service"),
            Document("other-tenant", "Connection pool", "pool timeout", tenant_id="tenant-b"),
        ]
    )

    results = index.search("connection pool timeout", FILTERS, top_k=5)

    assert [result.item_id for result in results] == ["global"]


def test_incident_history_is_isolated_per_tenant():
    store = IncidentMemoryStore()
    for tenant in ("tenant-a", "tenant-b"):
        store.save(
            IncidentMemory(
                tenant_id=tenant,
                incident_id=f"INC-{tenant}",
                service_name="payment-service",
                symptoms=["connection pool exhausted"],
                root_cause="pool too small",
                outcome="resolved",
            )
        )

    results = IncidentHistorySource(store).search("pool exhausted", FILTERS, top_k=5)

    assert [result.item_id for result in results] == ["memory:INC-tenant-a"]


def test_reciprocal_rank_fusion_rewards_agreement_and_keeps_best_score():
    fused = reciprocal_rank_fusion([[item("a", 0.2), item("b", 0.9)], [item("a", 0.6)]])

    assert [result.item_id for result in fused] == ["a", "b"]
    assert fused[0].relevance_score == 0.6


def test_retrieval_system_skips_unknown_sources_and_honours_no_retrieval():
    system = RetrievalSystem(
        [VectorIndex([Document("rb", "Pool", "connection pool")])], telemetry=Telemetry()
    )
    plan = RetrievalPlan(
        needs_retrieval=True,
        queries=[RetrievalQuery(query="connection pool", sources=["runbooks", "service_graph"], purpose="x")],
        rationale="test",
    )

    assert [result.item_id for result in system.retrieve(plan, FILTERS)] == ["rb"]
    assert system.retrieve(plan.model_copy(update={"needs_retrieval": False}), FILTERS) == []


def test_evaluator_rejects_other_services_and_retries_once():
    evaluator = RetrievalEvaluator(min_relevance=0.5, max_retries=1)
    items = [item("low", 0.1), item("foreign", 0.9, service="user-service")]

    first = evaluator.evaluate(items, "payment-service", retrieval_round=0)
    second = evaluator.evaluate(items, "payment-service", retrieval_round=1)

    assert first.decision == "retry"
    assert set(first.rejected_item_ids) == {"low", "foreign"}
    assert second.decision == "proceed_with_warning"
