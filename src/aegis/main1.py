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


def ask_llm(client: OpenAI, prompt: str) -> str:
    response = client.responses.create(
        model="gpt-4o-mini",
        input=prompt
    )

    return response.output_text


def main() -> None:
    client = create_client()

    answer = ask_llm(
        client,
        "Explain what an AI agent is in one sentence."
    )

    print(answer)

    decision = AgentDecision(
        action="get_logs",
        reason="We need more evidence about the incident.",
        target="payment-service",
        risk="low",
    )

    print(decision)
    print()
    print(decision.action)
    print(decision.reason)
    print(decision.model_dump())


if __name__ == "__main__":
    main()