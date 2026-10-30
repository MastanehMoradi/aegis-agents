import os

from dotenv import load_dotenv
from openai import OpenAI

from src.aegis.decisions import AgentDecision


def create_client() -> OpenAI:
    load_dotenv()

    api_key = os.getenv("OPENAI_API_KEY")

    if not api_key:
        raise RuntimeError(
            "OPENAI_API_KEY is not configured."
        )

    return OpenAI(api_key=api_key)


def ask_agent(
    client: OpenAI,
    incident: str,
) -> AgentDecision:

    response = client.responses.parse(
        model="YOUR_MODEL",
        input=[
            {
                "role": "system",
                "content": (
                    "You are Aegis, an AI incident response agent. "
                    "Analyze the incident and choose the next action. "
                    "Only choose an action allowed by the schema. "
                    "Do not execute any action."
                ),
            },
            {
                "role": "user",
                "content": incident,
            },
        ],
        text_format=AgentDecision,
    )

    return response.output_parsed


def main() -> None:
    client = create_client()

    incident = """
    Payment service has experienced a sudden increase in HTTP 500 errors.
    The error rate increased shortly after deployment 8472.
    """

    decision = ask_agent(client, incident)

    print("Agent decision:")
    print(decision)

    print("\nAction:", decision.action)
    print("Reason:", decision.reason)
    print("Target:", decision.target)
    print("Risk:", decision.risk)


if __name__ == "__main__":
    main()