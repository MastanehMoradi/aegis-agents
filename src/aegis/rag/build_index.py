
from dotenv import load_dotenv
from openai import OpenAI

from src.aegis.rag.knowledge import build_index


def main() -> None:
    load_dotenv()
    client = OpenAI()

    count = build_index(client)

    print(f"Indexed {count} document chunks.")


if __name__ == "__main__":
    main()
