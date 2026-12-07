class LLMError(Exception):
    pass


class ProviderUnavailableError(LLMError):
    """One provider failed; the router may fall back to the next candidate."""


class AllProvidersUnavailableError(LLMError):
    pass


class InvalidModelOutputError(LLMError):
    pass
