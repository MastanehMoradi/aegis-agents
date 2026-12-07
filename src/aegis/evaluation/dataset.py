import json
from pathlib import Path

from aegis.evaluation.schemas import EvaluationCase


def load_evaluation_dataset(path: str | Path) -> list[EvaluationCase]:
    dataset_path = Path(path)
    if not dataset_path.exists():
        raise FileNotFoundError(f"Evaluation dataset not found: {dataset_path}")

    cases: list[EvaluationCase] = []

    with dataset_path.open(encoding="utf-8") as file:
        for line_number, line in enumerate(file, start=1):
            if not line.strip():
                continue
            try:
                cases.append(EvaluationCase.model_validate(json.loads(line)))
            except Exception as exc:
                raise ValueError(
                    f"Invalid dataset entry at line {line_number}: {exc}"
                ) from exc

    if not cases:
        raise ValueError("Evaluation dataset is empty.")

    case_ids = [case.case_id for case in cases]
    if len(case_ids) != len(set(case_ids)):
        raise ValueError("Duplicate case_id found in evaluation dataset.")

    return cases
