from openai import OpenAI

from src.aegis.decisions import AgentDecision
from src.aegis.tools.registry import ToolRegistry


class AgentRuntime:

    def __init__(
        self,
        client: OpenAI,
        registry: ToolRegistry,
    ) -> None:
        self.client = client
        self.registry = registry

    def decide(
        self,
        messages: list[dict],
    ) -> AgentDecision:

        response = self.client.responses.parse(
            model="YOUR_MODEL",
            input=messages,
            text_format=AgentDecision,
        )

        return response.output_parsed

    def execute_tool(
        self,
        decision: AgentDecision,
    ) -> dict:

        return self.registry.execute(
            decision.action,
            **decision.arguments,
        )

    def validate_decision(
        self,
        decision: AgentDecision,
    ) -> None:

        if decision.action == "finish":
            return

        if not decision.arguments:
            raise ValueError(
                f"Tool '{decision.action}' requires arguments."
            )
        

    def run(
        self,
        user_goal: str,
        max_steps: int = 5,
    ) -> str:

        messages = [
            {
                "role": "system",
                "content": (
                    "You are Aegis, an AI incident response agent.\n"
                    "\n"
                    "Your job is to investigate incidents.\n"
                    "Use available tools when you need information.\n"
                    "Do not invent tool results.\n"
                    "When you have enough information, finish.\n"
                    "Only use actions allowed by the schema."
                ),
            },
            {
                "role": "user",
                "content": user_goal,
            },
        ]

        for step in range(max_steps):

            print(f"\n--- Agent step {step + 1} ---")

            decision = self.decide(messages)

            print("Action:", decision.action)
            print("Reason:", decision.reason)
            print("Arguments:", decision.arguments)

            if decision.action == "finish":
                return decision.reason

            self.validate_decision(decision)
            observation = self.execute_tool(decision)

            print("Observation:", observation)

            messages.append(
                {
                    "role": "assistant",
                    "content": decision.model_dump_json(),
                }
            )

            messages.append(
                {
                    "role": "user",
                    "content": (
                        "Tool observation:\n"
                        f"{observation}"
                    ),
                }
            )

        return (
            "The agent reached the maximum number "
            "of steps without finishing."
        )