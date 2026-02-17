from __future__ import annotations

from langchain_core.output_parsers import StrOutputParser
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.tools import tool

from shared.a2a_schema import A2AMessage
from shared.llm import as_json_text, get_chat_model


@tool
def estimate_steps(text: str) -> int:
    """Estimate number of plan steps from request length."""
    words = len(text.split())
    if words < 8:
        return 3
    if words < 20:
        return 5
    return 7


class PlannerAgent:
    def __init__(self) -> None:
        self.model = get_chat_model()
        self.prompt = ChatPromptTemplate.from_messages(
            [
                ("system", "You are a planning specialist. Return concrete, ordered steps."),
                (
                    "human",
                    "Input JSON: {payload_json}\nStep count hint: {step_hint}\n"
                    "Return brief plan rationale and phased approach.",
                ),
            ]
        )
        self.chain = self.prompt | self.model | StrOutputParser()

    def handle(self, message: A2AMessage) -> dict[str, object]:
        text = message.content.text or ""
        count = estimate_steps.invoke(text)
        rationale = self.chain.invoke(
            {
                "payload_json": as_json_text(
                    {
                        "intent": message.intent,
                        "thread_id": message.thread_id,
                        "text": text,
                    }
                ),
                "step_hint": count,
            }
        )

        steps = [f"Step {idx}: deterministic planning action {idx}" for idx in range(1, count + 1)]
        return {
            "step_count": count,
            "plan_rationale": rationale,
            "steps": steps,
        }
