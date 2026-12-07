from aegis.settings import PROJECT_ROOT

import pytest

from aegis.evaluation.dataset import (
    load_evaluation_dataset,
)


DATASET_PATH = PROJECT_ROOT / "datasets/evaluation/v1/incident_eval.jsonl"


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