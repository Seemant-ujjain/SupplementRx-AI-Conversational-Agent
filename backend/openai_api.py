"""Text-only subset of the OpenAI Chat Completions protocol."""

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator

CHAT_PATH = "/v1/chat/completions"
MODEL_ID = "supplementrx"
MAX_CONTEXT_MESSAGES = 41
MAX_CONTEXT_LENGTH = 48_000


class ChatMessage(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    role: Literal["user", "assistant"]
    content: str = Field(min_length=1, max_length=6000)


class ChatCompletionRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    model: str = Field(min_length=1, max_length=160)
    messages: list[ChatMessage] = Field(min_length=1, max_length=MAX_CONTEXT_MESSAGES)
    stream: bool = False
    n: Literal[1] = 1

    @field_validator("messages")
    @classmethod
    def validate_history(cls, messages):
        expected = ["user" if index % 2 == 0 else "assistant" for index in range(len(messages))]
        if [message.role for message in messages] != expected or messages[-1].role != "user":
            raise ValueError("Start and end with a user message and alternate user and assistant roles.")
        if any(len(message.content) > 2000 for message in messages if message.role == "user"):
            raise ValueError("User messages must be 2000 characters or fewer.")
        if sum(len(message.content) for message in messages) > MAX_CONTEXT_LENGTH:
            raise ValueError(f"Conversation context must be {MAX_CONTEXT_LENGTH} characters or fewer.")
        return messages


class Citation(BaseModel):
    id: str
    source: Literal["natmed", "dsld", "poison_control", "nih_ods"]
    title: str
    url: str | None = None
    excerpt: str | None = None
    kg_node_id: str | None = None
    review_status: str | None = None
    label_id: str | None = None


class SafetyStatus(BaseModel):
    level: Literal["general", "caution", "urgent"]
    message: str | None = None


class SupplementRxMetadata(BaseModel):
    status: Literal["answered", "needs_clarification", "insufficient_evidence", "safety_intercept"]
    safety: SafetyStatus
    citations: list[Citation]


class AssistantMessage(BaseModel):
    role: Literal["assistant"]
    content: str


class CompletionChoice(BaseModel):
    index: Literal[0]
    message: AssistantMessage
    finish_reason: Literal["stop"]


class ChatCompletion(BaseModel):
    id: str
    object: Literal["chat.completion"]
    created: int
    model: str
    choices: list[CompletionChoice]
    supplementrx: SupplementRxMetadata
