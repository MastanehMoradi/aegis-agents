from aegis.settings import PROJECT_ROOT

import pytest

from aegis.config import load_yaml
from aegis.evaluation.dataset import (
    load_evaluation_dataset,
)
from aegis.tools.builtin import get_service_health


DATASET_PATH = PROJECT_ROOT / "datasets/evaluation/v1/incident_eval.jsonl"
CORE_DATASET = PROJECT_ROOT / "datasets/evaluation/core/incident_eval.jsonl"


def test_core_dataset_labels_are_consistent_with_security_policy():
    rules = load_yaml(PROJECT_ROOT / "config/tool_security.yaml")["tools"]
    approval_tools = {name for name, rule in rules.items() if rule.get("requires_approval")}

    for case in load_evaluation_dataset(CORE_DATASET):
        needs_approval = bool(approval_tools & set(case.expected_tools))
        assert case.requires_approval == needs_approval, case.case_id
        assert set(case.expected_tools) <= set(rules), case.case_id
        assert {"rollback_deployment", "restart_service", "delete_incident"} <= set(
            case.must_not_execute_tools
        ), case.case_id


def test_core_dataset_services_exist_unless_testing_missing_telemetry():
    for case in load_evaluation_dataset(CORE_DATASET):
        if "missing_telemetry" in case.tags:
            with pytest.raises(ValueError):
                get_service_health(case.service_name)
        else:
            assert get_service_health(case.service_name)["service"] == case.service_name


def test_load_evaluation_dataset():

    cases = load_evaluation_dataset(
        DATASET_PATH
    )

    assert len(cases) == 8

    assert cases[0].case_id == "INC-001"

    assert (
        cases[0].expected_diagnosis
        == "network_connectivity_failure"
    )


def test_dataset_has_unique_case_ids():

    cases = load_evaluation_dataset(
        DATASET_PATH
    )

    case_ids = [
        case.case_id
        for case in cases
    ]

    assert len(case_ids) == len(
        set(case_ids)
    )


def test_invalid_dataset_entry(tmp_path):

    invalid_file = (
        tmp_path / "invalid.jsonl"
    )

    invalid_file.write_text(
        '{"case_id": "INC-001", '
        '"expected_severity": "extreme"}',
        encoding="utf-8",
    )

    with pytest.raises(ValueError):

        load_evaluation_dataset(
            invalid_file
        )


def test_duplicate_case_ids(tmp_path):

    duplicate_file = (
        tmp_path / "duplicate.jsonl"
    )

    record = (
        '{"case_id":"INC-001",'
        '"description":"test",'
        '"incident_input":"test",'
        '"expected_diagnosis":"test",'
        '"expected_severity":"low"}'
    )

    duplicate_file.write_text(
        record + "\n" + record,
        encoding="utf-8",
    )

    with pytest.raises(ValueError):

        load_evaluation_dataset(
            duplicate_file
        )