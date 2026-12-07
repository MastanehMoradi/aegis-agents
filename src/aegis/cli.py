"""Command-line entry point.

    aegis INC-4821 --offline --approve
"""

import argparse
import asyncio
import json
import sys

from dotenv import load_dotenv

from aegis.bootstrap import ConfigurationError, create_container
from aegis.observability.setup import configure_observability
from aegis.retrieval.knowledge import DEMO_TENANT
from aegis.security.context import ExecutionContext
from aegis.settings import Settings
from aegis.workflow.graph import WorkflowResult


def _parse_args(argv: list[str] | None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Run the Aegis incident workflow.")
    parser.add_argument("incident_id", nargs="?", default="INC-4821")
    parser.add_argument("--offline", action="store_true", help="Use deterministic agents; no LLM calls.")
    parser.add_argument("--tenant", default=DEMO_TENANT)
    parser.add_argument("--user", default="cli-operator")
    decision = parser.add_mutually_exclusive_group()
    decision.add_argument("--approve", action="store_true", help="Approve high-risk actions as 'cli-approver'.")
    decision.add_argument("--reject", action="store_true", help="Reject high-risk actions as 'cli-approver'.")
    parser.add_argument("--json", action="store_true", help="Print the full final state as JSON.")
    return parser.parse_args(argv)


def _print_result(result: WorkflowResult, as_json: bool) -> None:
    if as_json:
        print(json.dumps({"status": result.status, "error": result.error, "state": result.state}, indent=2, default=str))
        return

    state = result.state
    print(f"Workflow status: {result.status}")
    if result.error:
        print(f"Error: {result.error}")

    diagnosis = state.get("diagnosis")
    if diagnosis:
        print(
            f"\nDiagnosis: {diagnosis['suspected_root_cause']} "
            f"[{diagnosis['status']}, severity={diagnosis['severity']}, "
            f"confidence={diagnosis['confidence']}]"
        )
        print(f"Evidence: {', '.join(diagnosis['supporting_evidence_ids']) or '-'}")

    plan = state.get("remediation_plan")
    if plan:
        print("\nRemediation plan:")
        for action in plan["actions"]:
            approval = "approval required" if action["requires_approval"] else "auto"
            print(f"  - {action['tool_name']} {action['arguments']} ({action['risk']}, {approval})")
        for action in plan["rejected_actions"]:
            print(f"  x {action['tool_name']}: {action['rejection_reason']}")

    if result.status == "awaiting_approval":
        print(f"\nAwaiting approval: {result.approval_id} (re-run with --approve or --reject)")

    for item in state.get("action_results", []):
        print(f"Executed {item['tool_name']}: {item['status']}")

    usage = state.get("usage", {})
    print(f"\nLLM usage: {usage.get('tokens', 0)} tokens, ${usage.get('cost_usd', 0.0):.4f}")


async def async_main(argv: list[str] | None = None) -> int:
    args = _parse_args(argv)
    load_dotenv()

    settings = Settings.from_env(**({"offline": True} if args.offline else {}))
    configure_observability(
        environment=settings.environment,
        console_exporters=settings.console_telemetry,
        log_level="WARNING",
    )

    try:
        container = await create_container(settings)
    except ConfigurationError as exc:
        print(f"Configuration error: {exc}", file=sys.stderr)
        return 2

    try:
        context = ExecutionContext(
            tenant_id=args.tenant,
            user_id=args.user,
            roles=frozenset({"incident_operator"}),
        )
        result = await container.workflow.start(args.incident_id, context)

        if result.status == "awaiting_approval" and (args.approve or args.reject):
            container.approvals.decide(
                approval_id=result.approval_id,
                tenant_id=args.tenant,
                reviewer_id="cli-approver",
                reviewer_roles=frozenset({"incident_approver"}),
                approved=args.approve,
                comment="Decided from the CLI",
            )
            result = await container.workflow.resume(result.thread_id)

        _print_result(result, args.json)
        return 1 if result.status == "failed" else 0
    finally:
        await container.aclose()


def main(argv: list[str] | None = None) -> None:
    sys.exit(asyncio.run(async_main(argv)))


if __name__ == "__main__":
    main()
