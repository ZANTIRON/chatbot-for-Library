from typing import Optional, List
from pydantic import BaseModel, Field


class Message(BaseModel):
    role: str = Field(..., description="user|assistant|system")
    content: str


class ChatRequest(BaseModel):
    user_id: Optional[str] = Field(None, description="Application user id")
    role: Optional[str] = Field("user", description="user or admin")
    message: str
    mode: Optional[str] = Field("rule", description="rule or llm")


class ChatResponse(BaseModel):
    reply: str
    messages: Optional[List[Message]] = None
    meta: Optional[dict] = None
