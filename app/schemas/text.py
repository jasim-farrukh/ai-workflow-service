from enum import Enum

from pydantic import BaseModel, Field, field_validator


class TextTask(str, Enum):
    SUMMARIZE = "summarize"
    REWRITE_PROFESSIONAL = "rewrite_professional"
    EXTRACT_BULLETS = "extract_bullets"


class TextProcessRequest(BaseModel):
    text: str = Field(..., min_length=1, max_length=50_000, description="Input text to process.")
    task: TextTask = Field(..., description="Which transformation to apply.")

    @field_validator("text")
    @classmethod
    def strip_not_empty(cls, v: str) -> str:
        stripped = v.strip()
        if not stripped:
            raise ValueError("text cannot be empty or whitespace-only")
        return stripped


class TextProcessResponse(BaseModel):
    result: str = Field(..., description="Model output for the requested task.")
    task: TextTask
    provider: str = Field(..., description="Which LLM backend produced the result.")
