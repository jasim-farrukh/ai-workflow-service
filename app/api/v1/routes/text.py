from fastapi import APIRouter, Depends, status

from app.api.deps import get_text_processing_service
from app.schemas.text import TextProcessRequest, TextProcessResponse
from app.services.text_processing import TextProcessingService

router = APIRouter()


@router.post(
    "/process",
    response_model=TextProcessResponse,
    status_code=status.HTTP_200_OK,
    summary="Run an LLM-backed text transformation",
)
async def process_text(
    body: TextProcessRequest,
    service: TextProcessingService = Depends(get_text_processing_service),
) -> TextProcessResponse:
    result, provider = await service.process(body.text, body.task)
    return TextProcessResponse(result=result, task=body.task, provider=provider)
