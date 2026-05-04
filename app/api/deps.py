from typing import Annotated

from fastapi import Depends

from app.core.config import Settings, get_settings
from app.services.text_processing import TextProcessingService


def get_text_processing_service(
    settings: Annotated[Settings, Depends(get_settings)],
) -> TextProcessingService:
    return TextProcessingService(settings=settings)
