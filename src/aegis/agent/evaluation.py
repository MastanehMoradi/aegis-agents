from typing import Any


def evaluate_tool_usage(
    actual_tools: list[str],
    required_tools: list[str],
) -> dict[str, Any]:
    actual = set(actual_tools)
    required = set(required_tools)

    missing = sorted(required - actual)

    return {
        "passed": len(missing) == 0,
        "required_tools": sorted(required),
        "actual_tools": actual_tools,
        "missing_tools": missing,
    }

def evaluate_required_facts(
    answer: str,
    required_facts: list[str],
) -> dict:
    normalized = answer.casefold()

    found = [
        fact
        for fact in required_facts
        if fact.casefold() in normalized
    ]

    missing = [
        fact
        for fact in required_facts
        if fact.casefold() not in normalized
    ]

    return {
        "passed": len(missing) == 0,
        "found": found,
        "missing": missing,
    }

def evaluate_investigation(
    answer: str,
    actual_tools: list[str],
    required_tools: list[str],
    required_facts: list[str],
) -> dict:
    tool_result = evaluate_tool_usage(
        actual_tools,
        required_tools,
    )

    fact_result = evaluate_required_facts(
        answer,
        required_facts,
    )

    return {
        "passed": (
            tool_result["passed"]
            and fact_result["passed"]
        ),
        "tool_usage": tool_result,
        "required_facts": fact_result,
    }