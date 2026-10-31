from aegis.graph.state import InvestigationLoopState
from langgraph.graph import (
    StateGraph,
    START,
    END,
)

from langgraph.prebuilt import (
    ToolNode,
    tools_condition,
)

from langchain_core.messages import SystemMessage

from aegis.agents.investigation_agent import (
    InvestigationAgent,
    SYSTEM_PROMPT,
)
from langgraph.graph import StateGraph, START, END
from langgraph.prebuilt import ToolNode, tools_condition
from langchain_core.messages import SystemMessage, ToolMessage


    #           Incident ID
    #                |
    #                v
    #     Autonomous Investigation
    #                |
    #       Read-only tool loop
    #                |
    #                v
    #      Investigation Evidence
    #                |
    #                v
    #        LLM Diagnosis Agent
    #                |
    #                v
    #         Diagnosis Report
    #                |
    #                v
    #       Conditional Routing
    #          /           \
    #    More evidence    Plan
    #          |           |
    #          v           v
    #    Investigation   Approval
    #                      |
    #                      v
    #                   Execution



MAX_TOOL_CALLS = 6

class InvestigationLoop:

    def __init__(self, registry):

        self.agent = InvestigationAgent(registry)
        self.tools = self.agent.tools

        # Create ToolNode once
        self.tool_node = ToolNode(self.tools)

        self.builder = StateGraph(InvestigationLoopState)

        self.builder.add_node(
            "agent",
            self.agent_node,
        )

        # Register execute_tools instead of ToolNode directly
        self.builder.add_node(
            "tools",
            self.execute_tools,
        )

        self.builder.add_edge(START, "agent")

        self.builder.add_conditional_edges(
            "agent",
            tools_condition,
            {
                "tools": "tools",
                END: END,
            },
        )

        self.builder.add_edge("tools", "agent")

        self.graph = self.builder.compile()

    def agent_node(self, state):

        messages = [
            SystemMessage(content=SYSTEM_PROMPT)
        ] + state["messages"]

        response = self.agent.invoke(messages)

        return {
            "messages": [response]
        }

    # ADD THE METHOD HERE
    def execute_tools(self, state):

        last_message = state["messages"][-1]
        requested_calls = last_message.tool_calls

        current_count = state.get("tool_call_count", 0)

        if current_count + len(requested_calls) > MAX_TOOL_CALLS:

            results = [
                ToolMessage(
                    content=(
                        "Investigation tool-call budget reached. "
                        "Continue using the evidence already collected "
                        "or finish with an inconclusive result."
                    ),
                    tool_call_id=call["id"],
                )
                for call in requested_calls
            ]

            return {
                "messages": results,
                "tool_call_count": current_count,
            }

        result = self.tool_node.invoke(state)

        return {
            "messages": result["messages"],
            "tool_call_count": (
                current_count + len(requested_calls)
            ),
        }

    def run(self, incident_id: str):

        result = self.graph.invoke(
            {
                "messages": [
                    {
                        "role": "user",
                        "content": (
                            f"Investigate incident {incident_id}. "
                            "Collect evidence and provide a diagnosis."
                        ),
                    }
                ],
                "tool_call_count": 0,
            },
            config={
                "recursion_limit": 20,
            },
        )

        return result["messages"]