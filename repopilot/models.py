from pydantic import BaseModel, Field


class AskRequest(BaseModel):
    question: str = Field(..., min_length=1, max_length=4000)
    max_tool_rounds: int = Field(default=6, ge=1, le=12)


class ToolCallRecord(BaseModel):
    name: str
    arguments: dict
    result_preview: str


class AskResponse(BaseModel):
    answer: str
    tool_calls: list[ToolCallRecord]
    model: str

