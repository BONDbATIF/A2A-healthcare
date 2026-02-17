from __future__ import annotations

from langchain_core.output_parsers import StrOutputParser
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.tools import tool

from shared.a2a_schema import A2AMessage
from shared.llm import as_json_text, get_chat_model


@tool
def extract_keywords(text: str) -> str:
    """Extract deterministic pseudo-keywords from text."""
    words = [w.strip(".,!?;:").lower() for w in text.split() if len(w.strip(".,!?;:")) > 4]
    unique = []
    for word in words:
        if word not in unique:
            unique.append(word)
        if len(unique) >= 5:
            break
    return ", ".join(unique) if unique else "general"


class ResearchAgent:
    def __init__(self) -> None:
        self.model = get_chat_model()
        self.prompt = ChatPromptTemplate.from_messages(
            [
                ("system", "You are a research specialist. Produce concise factual-style summaries."),
                (
                    "human",
                    "Input JSON: {payload_json}\nKeywords: {keywords}\n"
                    "Return summary plus bullet facts.",
                ),
            ]
        )
        self.chain = self.prompt | self.model | StrOutputParser()

    def handle(self, message: A2AMessage) -> dict[str, object]:
        text = message.content.text or ""
        keywords = extract_keywords.invoke(text)
        summary = self.chain.invoke(
            {
                "payload_json": as_json_text(
                    {
                        "intent": message.intent,
                        "thread_id": message.thread_id,
                        "text": text,
                    }
                ),
                "keywords": keywords,
            }
        )

        facts = [
            "This demo uses stubbed facts and deterministic fallback outputs.",
            "Specialists communicate through A2A-style HTTP JSON messages.",
            "Concierge orchestrates and synthesizes specialist outputs.",
        ]

        return {
            "keywords": keywords,
            "research_summary": summary,
            "facts": facts,
        }
