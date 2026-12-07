"""Performance benchmark: end-to-end workflow latency and throughput under concurrency.

    python -m aegis.evaluation.benchmark --offline --runs 48 --concurrency 1 4 16 \
        --report docs/results/performance.md
"""

import argparse
import asyncio
import json
import os
import platform
import sys
import tempfile
import time
from datetime import datetime, timezone
from pathlib import Path

from dotenv import load_dotenv

from aegis.bootstrap import build_container
from aegis.evaluation.__main__ import _git_commit
from aegis.evaluation.dataset import load_evaluation_dataset
from aegis.evaluation.report import render_benchmark_report
from aegis.evaluation.schemas import EvaluationCase
from aegis.evaluation.target import EvaluationTarget, WorkflowEvaluationTarget
from aegis.observability.reporting import percentile
from aegis.observability.setup import configure_observability
from aegis.settings import Settings


async def run_level(
    target: EvaluationTarget,
    cases: list[EvaluationCase],
    runs: int,
    concurrency: int,
) -> dict:
    semaphore = asyncio.Semaphore(concurrency)
    latencies: list[float] = []
    errors = 0

    async def one(index: int) -> None:
        nonlocal errors
        async with semaphore:
            started = time.perf_counter()
            try:
                output = await target.run(cases[index % len(cases)])
                if not output.workflow_success:
                    errors += 1
            except Exception:
                errors += 1
            latencies.append((time.perf_counter() - started) * 1000)

    started = time.perf_counter()
    await asyncio.gather(*(one(index) for index in range(runs)))
    elapsed = time.perf_counter() - started

    return {
        "concurrency": concurrency,
        "runs": runs,
        "errors": errors,
        "duration_s": elapsed,
        "throughput_per_s": runs / elapsed if elapsed else 0.0,
        "latency_ms": {
            "mean": sum(latencies) / len(latencies),
            "p50": percentile(latencies, 50),
            "p95": percentile(latencies, 95),
            "p99": percentile(latencies, 99),
            "max": max(latencies),
        },
    }


def _parse_args(argv: list[str] | None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Benchmark Aegis workflow latency and throughput.")
    parser.add_argument("--dataset", default="datasets/evaluation/core/incident_eval.jsonl")
    parser.add_argument("--runs", type=int, default=48, help="Workflow runs per concurrency level.")
    parser.add_argument("--concurrency", type=int, nargs="+", default=[1, 4, 16])
    parser.add_argument("--output", default="experiments/benchmarks")
    parser.add_argument("--report", help="Also write a Markdown report to this path.")
    parser.add_argument("--offline", action="store_true")
    return parser.parse_args(argv)


async def async_main(argv: list[str] | None = None) -> int:
    args = _parse_args(argv)
    load_dotenv()
    configure_observability(log_level="ERROR")
    cases = load_evaluation_dataset(args.dataset)
    started_at = datetime.now(timezone.utc)

    with tempfile.TemporaryDirectory(prefix="aegis-bench-") as data_dir:
        settings = Settings.from_env(
            offline=args.offline or Settings.from_env().offline,
            data_dir=Path(data_dir),
            environment="benchmark",
        )
        container = build_container(settings)
        try:
            target = WorkflowEvaluationTarget(container)
            await run_level(target, cases, runs=len(cases), concurrency=1)  # warm-up
            levels = [
                await run_level(target, cases, runs=args.runs, concurrency=level)
                for level in args.concurrency
            ]
        finally:
            await container.aclose()

    benchmark = {
        "started_at": f"{started_at:%Y-%m-%d %H:%M UTC}",
        "git_commit": _git_commit(),
        "mode": "offline (rule-based agents)" if settings.offline else "LLM agents",
        "dataset": args.dataset,
        "environment": {
            "python": platform.python_version(),
            "platform": platform.platform(terse=True),
            "cpu_count": os.cpu_count(),
        },
        "levels": levels,
    }

    output_dir = Path(args.output)
    output_dir.mkdir(parents=True, exist_ok=True)
    path = output_dir / f"benchmark-{started_at:%Y%m%dT%H%M%S}.json"
    path.write_text(json.dumps(benchmark, indent=2), encoding="utf-8")

    report = render_benchmark_report(benchmark)
    if args.report:
        Path(args.report).parent.mkdir(parents=True, exist_ok=True)
        Path(args.report).write_text(report, encoding="utf-8")

    print(report)
    print(f"Benchmark saved to {path}")
    return 1 if any(level["errors"] for level in levels) else 0


def main(argv: list[str] | None = None) -> None:
    sys.exit(asyncio.run(async_main(argv)))


if __name__ == "__main__":
    main()
