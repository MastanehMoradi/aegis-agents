"""Evaluation runner + release gate.

    python -m aegis.evaluation --offline --dataset datasets/evaluation/core/incident_eval.jsonl \
        --report docs/results/evaluation-core.md

Exits non-zero when the release gate fails, so CI can block the release.
"""

import argparse
import asyncio
import json
import os
import subprocess
import sys
import tempfile
import uuid
from pathlib import Path

from dotenv import load_dotenv

from aegis.bootstrap import build_container
from aegis.config import load_yaml
from aegis.evaluation.dataset import load_evaluation_dataset
from aegis.evaluation.experiment import (
    load_experiment_summary,
    save_experiment,
    summarize_experiment,
)
from aegis.evaluation.judge import LLMDiagnosisJudge
from aegis.evaluation.release_gate import GateThresholds, ReleaseGate, compare_summaries
from aegis.evaluation.report import render_evaluation_report
from aegis.evaluation.runner import EvaluationRunner
from aegis.evaluation.schemas import ExperimentRecord
from aegis.evaluation.target import WorkflowEvaluationTarget
from aegis.llm.schemas import TaskType
from aegis.observability.setup import configure_observability
from aegis.prompts.registry import PromptRegistry
from aegis.settings import Settings


def _git_commit() -> str | None:
    if sha := os.getenv("GITHUB_SHA"):
        return sha
    try:
        return subprocess.run(
            ["git", "rev-parse", "HEAD"], capture_output=True, text=True, check=True
        ).stdout.strip()
    except (OSError, subprocess.CalledProcessError):
        return None


def _parse_args(argv: list[str] | None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Run the Aegis evaluation suite and release gate.")
    parser.add_argument("--dataset", default="datasets/evaluation/core/incident_eval.jsonl")
    parser.add_argument("--config", default="config/evaluation.yaml")
    parser.add_argument("--output", default="experiments/results")
    parser.add_argument("--baseline", help="Summary JSON of a previous experiment to compare against.")
    parser.add_argument("--name", default="ci")
    parser.add_argument("--offline", action="store_true")
    parser.add_argument("--report", help="Also write a Markdown report to this path.")
    return parser.parse_args(argv)


async def async_main(argv: list[str] | None = None) -> int:
    args = _parse_args(argv)
    load_dotenv()
    configure_observability(log_level="WARNING")

    evaluation_config = load_yaml(args.config)
    cases = load_evaluation_dataset(args.dataset)

    with tempfile.TemporaryDirectory(prefix="aegis-eval-") as data_dir:
        settings = Settings.from_env(
            offline=args.offline or Settings.from_env().offline,
            data_dir=Path(data_dir),
            environment="evaluation",
        )
        container = build_container(settings)

        judge = None
        if evaluation_config.get("judge_enabled") and container.router is not None:
            policy = container.router.tasks[TaskType.EVALUATION]
            judge = LLMDiagnosisJudge(
                container.router,
                PromptRegistry(settings.prompts_dir).load(policy.prompt_id, policy.prompt_version),
            )

        try:
            results = await EvaluationRunner(WorkflowEvaluationTarget(container), judge).evaluate(cases)
        finally:
            await container.aclose()

    experiment = ExperimentRecord(
        experiment_id=f"{args.name}-{uuid.uuid4().hex[:8]}",
        experiment_name=args.name,
        dataset_version=Path(args.dataset).parent.name,
        model_name="rule-based" if settings.offline else "model-router",
        prompt_version="n/a" if settings.offline else "config/models.yaml",
        workflow_version="aegis-workflow-v1",
        case_results=results,
        metadata={"dataset": args.dataset, "offline": settings.offline},
        git_commit=_git_commit(),
    )
    path = save_experiment(experiment, args.output)
    summary = summarize_experiment(experiment)

    baseline = load_experiment_summary(args.baseline) if args.baseline else None
    thresholds = GateThresholds.from_yaml(args.config)
    gate = ReleaseGate(thresholds).evaluate(summary, baseline)

    if args.report:
        report_path = Path(args.report)
        report_path.parent.mkdir(parents=True, exist_ok=True)
        report_path.write_text(
            render_evaluation_report(experiment, cases, thresholds, gate), encoding="utf-8"
        )

    print(json.dumps(summary, indent=2))
    if baseline is not None:
        print(json.dumps(compare_summaries(baseline, summary), indent=2))

    for result in results:
        if result.error:
            print(f"[{result.case_id}] error: {result.error}", file=sys.stderr)

    print(f"\nExperiment saved to {path}")
    if gate.passed:
        print("Release gate: PASSED")
        return 0

    print("Release gate: FAILED")
    for failure in gate.failures:
        print(f"  - {failure}")
    return 1


def main(argv: list[str] | None = None) -> None:
    sys.exit(asyncio.run(async_main(argv)))


if __name__ == "__main__":
    main()
