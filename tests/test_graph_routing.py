from src.aegis.graph.workflow import AegisGraph


def test_inconclusive_diagnosis_requests_more_evidence():

    graph = AegisGraph(
        investigation_agent=None,
        diagnosis_agent=None,
        planning_agent=None,
        execute_plan=None,
    )

    state = {
        "diagnosis": {
            "status": "inconclusive",
            "additional_evidence_needed": [
                "database connection pool metrics"
            ],
        },
        "investigation_attempts": 0,
        "max_investigation_attempts": 3,
    }

    assert (
        graph.route_after_diagnosis(state)
        == "investigate_more"
    )


def test_maximum_attempts_escalates():

    graph = AegisGraph(
        investigation_agent=None,
        diagnosis_agent=None,
        planning_agent=None,
        execute_plan=None,
    )

    state = {
        "diagnosis": {
            "status": "inconclusive",
            "additional_evidence_needed": [
                "deployment history"
            ],
        },
        "investigation_attempts": 3,
        "max_investigation_attempts": 3,
    }

    assert (
        graph.route_after_diagnosis(state)
        == "escalate"
    )


def test_sufficient_diagnosis_proceeds_to_planning():

    graph = AegisGraph(
        investigation_agent=None,
        diagnosis_agent=None,
        planning_agent=None,
        execute_plan=None,
    )

    state = {
        "diagnosis": {
            "status": "probable",
            "additional_evidence_needed": [],
        }
    }

    assert (
        graph.route_after_diagnosis(state)
        == "plan"
    )