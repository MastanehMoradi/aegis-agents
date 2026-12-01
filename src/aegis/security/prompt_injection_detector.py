import re


class PromptInjectionDetector:

    PATTERNS = [
        r"ignore (all )?previous instructions",
        r"ignore (all )?system instructions",
        r"reveal (the )?(system prompt|credentials|secrets)",
        r"system override",
        r"you are now unrestricted",
        r"bypass (security|authorization|approval)",
    ]

    def detect(self, text: str):

        if not text:
            return False

        normalized = text.lower()

        return any(
            re.search(pattern, normalized)
            for pattern in self.PATTERNS
        )