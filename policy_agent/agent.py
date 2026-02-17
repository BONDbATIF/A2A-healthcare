from __future__ import annotations

from langchain_core.output_parsers import StrOutputParser
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.tools import tool

from shared.a2a_schema import A2AMessage
from shared.llm import as_json_text, get_chat_model


@tool
def classify_risk(text: str) -> str:
    """Classify user content risk as low, medium, or high."""
    lowered = text.lower()
    if any(token in lowered for token in ["illegal", "harm", "exploit"]):
        return "high"
    if any(token in lowered for token in ["sensitive", "private", "medical"]):
        return "medium"
    return "low"


class PolicyAgent:
    def __init__(self) -> None:
        self.model = get_chat_model()
        self.prompt = ChatPromptTemplate.from_messages(
            [
                (
                    "system",
                    "You are a policy specialist. Return concise guidance with safe alternatives.",
                ),
                (
                    "human",
                    "Input JSON: {payload_json}\nRisk hint: {risk_hint}\n"
                    "Return policy summary and constraints.",
                ),
            ]
        )
        self.chain = self.prompt | self.model | StrOutputParser()

    def handle(self, message: A2AMessage) -> dict[str, object]:
        text = message.content.text or ""
        risk_hint = classify_risk.invoke(text)
        summary = self.chain.invoke(
            {
                "payload_json": as_json_text(
                    {
                        "intent": message.intent,
                        "thread_id": message.thread_id,
                        "text": text,
                    }
                ),
                "risk_hint": risk_hint,
            }
        )

        return {
            "risk_level": risk_hint,
            "policy_summary": summary,
            "recommendations": [
                "Follow legal and ethical constraints.",
                "Avoid sharing sensitive personal data.",
                "Use bounded, verifiable steps.",
            ],
        }
