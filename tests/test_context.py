from src.aegis.agent.context import ContextBudget


def test_default_budget_is_valid():
    budget = ContextBudget()
    assert budget.is_valid


def test_budget_rejects_overallocation():
    budget = ContextBudget(
        max_input_tokens=5_000,
        response_reserve_tokens=1_000,
        instructions_tokens=2_000,
        evidence_tokens=2_000,
        history_tokens=2_000,
    )

    assert not budget.is_valid



from src.aegis.agent.context import select_evidence


def test_select_evidence_respects_character_budget():
    passages = [
        {"source": "a.md", "text": "A" * 10},
        {"source": "b.md", "text": "B" * 10},
        {"source": "c.md", "text": "C" * 10},
    ]

    result = select_evidence(passages, max_chars=24)

    assert result == passages[:2]