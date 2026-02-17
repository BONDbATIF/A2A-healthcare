from __future__ import annotations

from fastapi import FastAPI
from fastapi.responses import JSONResponse

from research_agent.agent import ResearchAgent
from shared.a2a_schema import A2AMessage, AgentCard, AgentIdentity, Capability, MessageContent, TraceInfo
from shared.utils import configure_logging, new_id, utc_now_iso

SERVICE_ID = "research_agent"
SERVICE_NAME = "Research Agent"
SERVICE_PORT = 8002

logger = configure_logging(SERVICE_ID)
app = FastAPI(title=SERVICE_NAME)
agent = ResearchAgent()


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok", "service": SERVICE_ID}


@app.get("/.well-known/agent-card.json")
def agent_card() -> dict:
    card = AgentCard(
        agent_id=SERVICE_ID,
        name=SERVICE_NAME,
        description="Generates concise research-style summaries and supporting facts.",
        endpoint=f"http://localhost:{SERVICE_PORT}/a2a/message",
        capabilities=[
            Capability(
                intent="research_summary",
                description="Produce topic summary and structured facts.",
                input_schema={"type": "object", "properties": {"text": {"type": "string"}}},
                output_schema={
                    "type": "object",
                    "properties": {
                        "keywords": {"type": "string"},
                        "research_summary": {"type": "string"},
                        "facts": {"type": "array", "items": {"type": "string"}},
                    },
                },
            )
        ],
        version="0.1.0",
        metadata={"a2a_version": "0.1-demo"},
    )
    return card.model_dump()


@app.post("/a2a/message")
def receive_message(message: A2AMessage) -> JSONResponse:
    logger.info(
        "A2A request received thread_id=%s message_id=%s intent=%s",
        message.thread_id,
        message.message_id,
        message.intent,
    )

    try:
        output = agent.handle(message)
        response = A2AMessage(
            version="0.1-demo",
            message_id=new_id(),
            thread_id=message.thread_id,
            sender=AgentIdentity(id=SERVICE_ID, name=SERVICE_NAME),
            recipient=message.sender,
            timestamp=utc_now_iso(),
            type="response",
            intent=message.intent,
            content=MessageContent(text="Research summary complete.", data=output),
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
            content=MessageContent(text=f"Research agent failed: {exc}", data={"error": str(exc)}),
            trace=TraceInfo(parent_message_id=message.message_id),
        )
        logger.exception("Research agent failure thread_id=%s message_id=%s", message.thread_id, message.message_id)
        return JSONResponse(err.model_dump(), status_code=500)
