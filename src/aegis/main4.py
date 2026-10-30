from dotenv import load_dotenv
import os

from openai import OpenAI

from src.aegis.agent.runtime import AgentRuntime
from src.aegis.tools.registry import create_default_registry


def create_client() -> OpenAI:
    load_dotenv()

    api_key = os.getenv("OPENAI_API_KEY")

    if not api_key:
        raise RuntimeError(
            "OPENAI_API_KEY is not configured."
        )

    return OpenAI(api_key=api_key)


def main() -> None:

    client = create_client()

    registry = create_default_registry()

    agent = AgentRuntime(
        client=client,
        registry=registry,
    )

    result = agent.run(
        """
        Investigate incident INC-4821.
        Determine the current state of the affected service.
        Use the available tools and provide a concise conclusion.
        """
    )

    print("\n=== Final Result ===")
    print(result)


if __name__ == "__main__":
    main()