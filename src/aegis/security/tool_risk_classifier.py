from aegis.security.risk import ToolRiskLevel


class ToolRiskClassifier:

    def __init__(self, configs):

        self.configs = configs

    def classify(self, tool_name: str):

        config = self.configs.get(tool_name)

        if config is None:

            # Unknown tools fail closed.
            return ToolRiskLevel.CRITICAL

        return config.risk_level