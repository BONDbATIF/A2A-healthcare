from __future__ import annotations

import asyncio
import os
from typing import Any

import httpx
from langchain_core.output_parsers import StrOutputParser
from langchain_core.prompts import ChatPromptTemplate

from shared.a2a_schema import A2AMessage, AgentIdentity, MessageContent, ThreadRecord, TraceInfo
from shared.llm import as_json_text, get_chat_model
from shared.utils import configure_logging, new_id, utc_now_iso

logger = configure_logging("concierge")


class ConciergeAgent:
    def __init__(self) -> None:
        self.model = get_chat_model()
        self.synthesis_prompt = ChatPromptTemplate.from_messages(
            [
                (
                    "system",
                    "You are a concierge orchestrator. Combine specialist outputs into one clear response.",
                ),
                (
                    "human",
                    "User text: {user_text}\nSpecialist JSON: {specialist_json}\n"
                    "Provide a concise final answer with policy-aware, factual, actionable guidance.",
                ),
            ]
        )
        self.synthesis_chain = self.synthesis_prompt | self.model | StrOutputParser()

        self.concierge_identity = AgentIdentity(id="concierge", name="Concierge")
        self.specialists: dict[str, tuple[str, AgentIdentity]] = {
            "policy_check": (
                os.getenv("POLICY_AGENT_URL", "http://policy_agent:8001"),
                AgentIdentity(id="policy_agent", name="Policy Agent"),
            ),
            "research_summary": (
                os.getenv("RESEARCH_AGENT_URL", "http://research_agent:8002"),
                AgentIdentity(id="research_agent", name="Research Agent"),
            ),
            "plan": (
                os.getenv("PLANNER_AGENT_URL", "http://planner_agent:8003"),
                AgentIdentity(id="planner_agent", name="Planner Agent"),
            ),
        }

        self.threads: dict[str, ThreadRecord] = {}

    async def _call_specialist(
        self,
        thread_id: str,
        user_text: str,
        intent: str,
        base_url: str,
        recipient: AgentIdentity,
    ) -> tuple[A2AMessage, A2AMessage]:
        request_msg = A2AMessage(
            version="0.1-demo",
            message_id=new_id(),
            thread_id=thread_id,
            sender=self.concierge_identity,
            recipient=recipient,
            timestamp=utc_now_iso(),
            type="request",
            intent=intent,
            content=MessageContent(text=user_text, data={"user_text": user_text}),
            trace=TraceInfo(parent_message_id=None),
        )

        logger.info(
            "A2A request dispatch thread_id=%s message_id=%s intent=%s recipient=%s",
            thread_id,
            request_msg.message_id,
            intent,
            recipient.id,
        )

        try:
            async with httpx.AsyncClient(timeout=10.0) as client:
                resp = await client.post(f"{base_url}/a2a/message", json=request_msg.model_dump())
            resp.raise_for_status()
            parsed = A2AMessage.model_validate(resp.json())
            logger.info(
                "A2A response received thread_id=%s message_id=%s parent_message_id=%s",
                thread_id,
                parsed.message_id,
                parsed.trace.parent_message_id if parsed.trace else None,
            )
            return request_msg, parsed
        except Exception as exc:
            logger.exception(
                "A2A specialist call failed thread_id=%s message_id=%s intent=%s",
                thread_id,
                request_msg.message_id,
                intent,
            )
            error_msg = A2AMessage(
                version="0.1-demo",
                message_id=new_id(),
                thread_id=thread_id,
                sender=recipient,
                recipient=self.concierge_identity,
                timestamp=utc_now_iso(),
                type="error",
                intent=intent,
                content=MessageContent(
                    text=f"Specialist call failed: {exc}",
                    data={"error": str(exc), "intent": intent, "recipient": recipient.id},
                ),
                trace=TraceInfo(parent_message_id=request_msg.message_id),
            )
            return request_msg, error_msg

    async def chat(self, user_text: str) -> tuple[str, str, list[A2AMessage]]:
        thread_id = new_id()
        timeline: list[A2AMessage] = []

        user_event = A2AMessage(
            version="0.1-demo",
            message_id=new_id(),
            thread_id=thread_id,
            sender=AgentIdentity(id="user", name="User"),
            recipient=self.concierge_identity,
            timestamp=utc_now_iso(),
            type="event",
            intent="user_chat",
            content=MessageContent(text=user_text, data={"source": "chat"}),
            trace=TraceInfo(parent_message_id=None),
        )
        timeline.append(user_event)

        tasks = [
            self._call_specialist(thread_id, user_text, intent, base_url, recipient)
            for intent, (base_url, recipient) in self.specialists.items()
        ]
        results = await asyncio.gather(*tasks)

        specialist_data: dict[str, Any] = {}
        for request_msg, response_msg in results:
            timeline.append(request_msg)
            timeline.append(response_msg)
            specialist_data[request_msg.intent] = {
                "message_type": response_msg.type,
                "text": response_msg.content.text,
                "data": response_msg.content.data,
            }

        try:
            answer = self.synthesis_chain.invoke(
                {
                    "user_text": user_text,
                    "specialist_json": as_json_text(specialist_data),
                }
            )
        except Exception as exc:
            logger.exception("Synthesis failed thread_id=%s", thread_id)
            answer = (
                "Concierge fallback answer: specialists responded, but synthesis failed. "
                f"Error: {exc}. Data: {as_json_text(specialist_data)}"
            )

        final_event = A2AMessage(
            version="0.1-demo",
            message_id=new_id(),
            thread_id=thread_id,
            sender=self.concierge_identity,
            recipient=AgentIdentity(id="user", name="User"),
            timestamp=utc_now_iso(),
            type="event",
            intent="final_answer",
            content=MessageContent(text=answer, data={"status": "completed"}),
            trace=TraceInfo(parent_message_id=user_event.message_id),
        )
        timeline.append(final_event)

        self.threads[thread_id] = ThreadRecord(status="completed", timeline=timeline, answer=answer)
        return thread_id, answer, timeline

    def get_thread(self, thread_id: str) -> ThreadRecord | None:
        return self.threads.get(thread_id)
