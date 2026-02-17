from __future__ import annotations

from typing import Any

from fastapi.testclient import TestClient

import concierge.agent as concierge_agent_module
from concierge.main import app as concierge_app
from planner_agent.main import app as planner_app
from policy_agent.main import app as policy_app
from research_agent.main import app as research_app


class FakeHTTPResponse:
    def __init__(self, payload: dict[str, Any], status_code: int = 200) -> None:
        self._payload = payload
        self.status_code = status_code

    def raise_for_status(self) -> None:
        if self.status_code >= 400:
            raise RuntimeError(f"HTTP error {self.status_code}")

    def json(self) -> dict[str, Any]:
        return self._payload


class RoutedAsyncClient:
    def __init__(self, timeout: float = 10.0) -> None:
        self.timeout = timeout
        self._clients = {
            "http://policy_agent:8001": TestClient(policy_app),
            "http://research_agent:8002": TestClient(research_app),
            "http://planner_agent:8003": TestClient(planner_app),
        }

    async def __aenter__(self) -> "RoutedAsyncClient":
        return self

    async def __aexit__(self, exc_type, exc, tb) -> None:
        for client in self._clients.values():
            client.close()

    async def post(self, url: str, json: dict[str, Any]) -> FakeHTTPResponse:
        for base_url, client in self._clients.items():
            if url.startswith(base_url):
                path = url.replace(base_url, "", 1)
                response = client.post(path, json=json)
                return FakeHTTPResponse(response.json(), status_code=response.status_code)
        return FakeHTTPResponse({"detail": "not found"}, status_code=404)


def test_concierge_chat_flow(monkeypatch) -> None:
    monkeypatch.setattr(concierge_agent_module.httpx, "AsyncClient", RoutedAsyncClient)

    client = TestClient(concierge_app)
    response = client.post("/chat", json={"text": "Help me plan a safe project kickoff"})

    assert response.status_code == 200
    body = response.json()
    assert body["answer"]

    timeline = body["timeline"]
    intents = [msg["intent"] for msg in timeline]
    assert "policy_check" in intents
    assert "research_summary" in intents
    assert "plan" in intents

    responses = [msg for msg in timeline if msg["type"] in ["response", "error"]]
    assert responses
    assert all(msg.get("trace", {}).get("parent_message_id") for msg in responses)
