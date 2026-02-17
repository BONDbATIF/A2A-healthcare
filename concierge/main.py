from __future__ import annotations

from fastapi import FastAPI, HTTPException
from fastapi.responses import JSONResponse

from concierge.agent import ConciergeAgent
from shared.a2a_schema import (
    A2AMessage,
    AgentCard,
    AgentIdentity,
    Capability,
    ChatRequest,
    ChatResponse,
    MessageContent,
    TraceInfo,
)
from shared.utils import configure_logging, new_id, utc_now_iso

SERVICE_ID = "concierge"
SERVICE_NAME = "Concierge"
SERVICE_PORT = 8000

app = FastAPI(title=SERVICE_NAME)
agent = ConciergeAgent()
logger = configure_logging(SERVICE_ID)


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok", "service": SERVICE_ID}


@app.get("/.well-known/agent-card.json")
def agent_card() -> dict:
    card = AgentCard(
        agent_id=SERVICE_ID,
        name=SERVICE_NAME,
        description="Orchestrates specialist agents via A2A-style HTTP messaging.",
        endpoint=f"http://localhost:{SERVICE_PORT}/a2a/message",
        capabilities=[
            Capability(
                intent="orchestrate",
                description="Fan-out to policy/research/planner and synthesize response.",
                input_schema={"type": "object", "properties": {"text": {"type": "string"}}},
                output_schema={
                    "type": "object",
                    "properties": {
                        "thread_id": {"type": "string"},
                        "answer": {"type": "string"},
                        "timeline": {"type": "array"},
                    },
                },
            )
        ],
        version="0.1.0",
        metadata={"a2a_version": "0.1-demo", "entrypoints": ["/chat", "/threads/{thread_id}"]},
    )
    return card.model_dump()


@app.post("/chat", response_model=ChatResponse)
async def chat(request: ChatRequest) -> ChatResponse:
    thread_id, answer, timeline = await agent.chat(request.text)
    return ChatResponse(thread_id=thread_id, answer=answer, timeline=timeline)


@app.post("/a2a/message")
async def a2a_message(message: A2AMessage) -> JSONResponse:
    logger.info(
        "A2A request received thread_id=%s message_id=%s intent=%s",
        message.thread_id,
        message.message_id,
        message.intent,
    )
    try:
        _, answer, timeline = await agent.chat(message.content.text or "")
        response = A2AMessage(
            version="0.1-demo",
            message_id=new_id(),
            thread_id=message.thread_id,
            sender=AgentIdentity(id=SERVICE_ID, name=SERVICE_NAME),
            recipient=message.sender,
            timestamp=utc_now_iso(),
            type="response",
            intent=message.intent,
            content=MessageContent(
                text="Concierge orchestration complete.",
                data={"answer": answer, "timeline_length": len(timeline)},
            ),
            trace=TraceInfo(parent_message_id=message.message_id),
        )
        logger.info(
            "A2A response sent thread_id=%s message_id=%s parent_message_id=%s",
            response.thread_id,
            response.message_id,
            message.message_id,
        )
        return JSONResponse(response.model_dump())
    except Exception as exc:  # pragma: no cover - defensive path
        err = A2AMessage(
            version="0.1-demo",
            message_id=new_id(),
            thread_id=message.thread_id,
            sender=AgentIdentity(id=SERVICE_ID, name=SERVICE_NAME),
            recipient=message.sender,
            timestamp=utc_now_iso(),
            type="error",
            intent=message.intent,
            content=MessageContent(text=f"Concierge failure: {exc}", data={"error": str(exc)}),
            trace=TraceInfo(parent_message_id=message.message_id),
        )
        logger.exception("Concierge A2A failure thread_id=%s message_id=%s", message.thread_id, message.message_id)
        return JSONResponse(err.model_dump(), status_code=500)


@app.get("/threads/{thread_id}")
def get_thread(thread_id: str) -> dict:
    record = agent.get_thread(thread_id)
    if record is None:
        raise HTTPException(status_code=404, detail="Thread not found")
    return record.model_dump()
