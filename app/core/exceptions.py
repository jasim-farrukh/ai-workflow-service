class AppError(Exception):
    """Base application error with a stable machine-facing code."""

    def __init__(self, message: str, code: str = "app_error") -> None:
        self.message = message
        self.code = code
        super().__init__(message)


class LLMProviderError(AppError):
    def __init__(self, message: str) -> None:
        super().__init__(message, code="llm_provider_error")


class LLMConfigurationError(AppError):
    def __init__(self, message: str) -> None:
        super().__init__(message, code="llm_configuration_error")
