
import json
from typing import Any

from aegis.agent import evidence
from aegis.agent.planner import create_incident_plan
from aegis.observability import log_llm_usage
from aegis.security import execution_service
from openai import OpenAI

from src.aegis.agent.state import (
    AgentState,
    ToolExecutionRecord,
)
from src.aegis.tools.registry import ToolRegistry

from src.aegis.agent.evidence import (
    EvidenceItem,
    classify_tool_source,
)



class AgentRuntime:
    def __init__(
        self,
        client: OpenAI,
        registry: ToolRegistry,
    ) -> None:
        self.client = client
        self.registry = registry

    def run(
        self,
        user_goal: str,
        incident_id: str,
        max_steps: int = 5,
    ) -> str:
        state = AgentState(
            goal=user_goal,
            messages=[
                {
                    "role": "system",
                    "content": (
                        "You are Aegis, an incident investigation "
                        "agent. Use available tools to gather evidence. "
                        "Do not invent operational facts. "
                        "Do not claim an action succeeded unless "
                        "the tool result confirms it."
                    ),
                },
                {
                    "role": "user",
                    "content": user_goal,
                },
            ],
        )


        
        state.plan = create_incident_plan(incident_id)
        tools = self.registry.openai_tools()

        while state.step_count < max_steps:
            state.step_count += 1
            print(f"\n--- Step {state.step_count} ---")

            outcome = execution_service.execute(
                tool_name=tool_name,
                arguments=arguments,
                trace_id=workflow.trace_id,
                reason=decision.reason,
                evidence=evidence,
            )

            if outcome.status == "approval_required":
                workflow = workflow_service.transition(
                    workflow.workflow_id,
                    "awaiting_approval",
                    pending_approval_id=outcome.approval_id,
                )

                return {
                    "status": "approval_required",
                    "workflow_id": workflow.workflow_id,
                    "approval_id": outcome.approval_id,
                    "incident_id": workflow.incident_id,
                }


            # ??????

            response = self.client.responses.create(
                model="YOUR_MODEL",
                input=state.messages,
                tools=tools,
            )

            # Preserve the complete response items, including
            # function calls and any associated model items.
            state.messages.extend(response.output)

            function_calls = [
                item
                for item in response.output
                if item.type == "function_call"
            ]

            if not function_calls:
                state.final_answer = response.output_text
                state.status = "completed"
                return state.final_answer

            for call in function_calls:
                arguments = json.loads(call.arguments)

                try:
                    result = self.registry.execute(
                        call.name,
                        arguments,
                    )

                    record = ToolExecutionRecord(
                        tool_name=call.name,
                        arguments=arguments,
                        result=result,
                        status="success",
                    )

                    source_type = classify_tool_source(record.tool_name)
                    state.evidence.append(
                    EvidenceItem(
                        source_type=source_type,
                        source=record.tool_name,
                        content=record.result,
                      )
                    )

                    state.observations.append(result)


                    # log_llm_usage(
                    # trace_id=trace_id,
                    # model="YOUR_CONFIGURED_MODEL",
                    # input_tokens=response.usage.input_tokens,
                    # output_tokens=response.usage.output_tokens,
                    # duration_ms=elapsed_ms,
                    # )

                     # result = observe_operation(
                        # "get_service_health",
                        # trace_id,
                        # lambda: registry.execute(
                        #     "get_service_health",
                        #     {"service_name": "payment-service"},
                        # ),
                        # )

                    output = json.dumps({
                        "ok": True,
                        "result": result,
                    })

                except Exception as exc:
                    error_message = (
                        f"{type(exc).__name__}: {exc}"
                    )
                    state.errors.append(error_message)

                    record = ToolExecutionRecord(
                        tool_name=call.name,
                        arguments=arguments,
                        status="failed",
                        error=error_message,
                    )

                    output = json.dumps({
                        "ok": False,
                        "error": error_message,
                    })

                state.tool_history.append(record)

                state.messages.append({
                    "type": "function_call_output",
                    "call_id": call.call_id,
                    "output": output,
                })

            state.status = "max_steps_reached"
            state.final_answer = (
                "Investigation stopped because the maximum "
                "number of steps was reached."
             )
        return state.final_answer
