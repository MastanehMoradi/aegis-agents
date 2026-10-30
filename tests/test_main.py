from aegis.main1 import ask_llm


class FakeClient:
    class Responses:
        @staticmethod
        def create(**kwargs):
            class FakeResponse:
                output_text = "This is a test response."

            return FakeResponse()

    responses = Responses()


def test_ask_llm():
    client = FakeClient()

    result = ask_llm(
        client,
        "Hello"
    )

    assert result == "This is a test response."