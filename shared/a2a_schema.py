from __future__ import annotations

from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field

from shared.utils import new_id, utc_now_iso

A2AVersion = Literal["0.1-demo"]
MessageType = Literal["request", "response", "event", "error"]


class AgentIdentity(BaseModel):
    id: str
    name: str


class MessageContent(BaseModel):
    text: str | None = None
    data: Any | None = None


class Artifact(BaseModel):
    id: str
    kind: str
    mime: str
    data: Any


class TraceInfo(BaseModel):
    parent_message_id: str | None = None


class A2AMessage(BaseModel):
    model_config = ConfigDict(extra="forbid")

    version: A2AVersion = "0.1-demo"
    message_id: str = Field(default_factory=new_id)
    thread_id: str = Field(default_factory=new_id)
    sender: AgentIdentity
    recipient: AgentIdentity
    timestamp: str = Field(default_factory=utc_now_iso)
    type: MessageType
    intent: str
    content: MessageContent
    artifacts: list[Artifact] | None = None
    trace: TraceInfo | None = None


class Capability(BaseModel):
    intent: str
    description: str
    input_schema: dict[str, Any]
    output_schema: dict[str, Any]


class AgentCard(BaseModel):
    agent_id: str
    name: str
    description: str
    endpoint: str
    capabilities: list[Capability]
    version: str
    metadata: dict[str, Any] = Field(default_factory=dict)


class ChatRequest(BaseModel):
    text: str


class ChatResponse(BaseModel):
    thread_id: str
    answer: str
    timeline: list[A2AMessage]


class ThreadRecord(BaseModel):
    status: str
    timeline: list[A2AMessage]
    answer: str | None = None
