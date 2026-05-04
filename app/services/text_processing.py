from typing import Optional, Tuple

from app.core.config import Settings, get_settings
from app.schemas.text import TextTask
from app.services.llm_providers import LLMProvider, build_llm_provider


class TextProcessingService:
    def __init__(
        self,
        settings: Optional[Settings] = None,
        provider: Optional[LLMProvider] = None,
    ) -> None:
        self._settings = settings or get_settings()
        self._provider = provider or build_llm_provider(self._settings)

    async def process(self, text: str, task: TextTask) -> Tuple[str, str]:
        result = await self._provider.complete(task, text)
        return result, self._provider.name
