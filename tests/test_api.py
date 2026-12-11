from fastapi.testclient import TestClient

import app.api as api_module
from app.agent import AgentResponse, I_DONT_KNOW


class FakeAgent:
    def __init__(self):
        self.calls = []

    def ask(self, question, api_key):
        self.calls.append((question, api_key))
        return AgentResponse(
            answer="Employees may work remotely for up to 20 days.",
            citations=("Employee Handbook v1, 5.3",),
        )


def test_ask_returns_answer_and_citations(monkeypatch):
    fake = FakeAgent()
    monkeypatch.setattr(api_module, "get_agent", lambda: fake)

    response = TestClient(api_module.app).post(
        "/ask",
        headers={"X-API-Key": "test-key"},
        json={"question": "How many remote days are allowed?"},
    )

    assert response.status_code == 200
    assert response.json() == {
        "answer": "Employees may work remotely for up to 20 days.",
        "citations": ["Employee Handbook v1, 5.3"],
    }
    assert fake.calls == [
        ("How many remote days are allowed?", "test-key"),
    ]


def test_empty_question_refuses_without_using_agent(monkeypatch):
    def unexpected_agent():
        raise AssertionError("agent should not run for an empty question")

    monkeypatch.setattr(api_module, "get_agent", unexpected_agent)
    response = TestClient(api_module.app).post("/ask", json={"question": "  "})

    assert response.status_code == 200
    assert response.json() == {"answer": I_DONT_KNOW, "citations": []}


def test_missing_api_key_is_401(monkeypatch):
    class UnauthorizedAgent:
        def ask(self, question, api_key):
            from app.auth.keys import Unauthorized

            raise Unauthorized()

    monkeypatch.setattr(api_module, "get_agent", lambda: UnauthorizedAgent())
    response = TestClient(api_module.app).post(
        "/ask",
        json={"question": "What is the leave policy?"},
    )

    assert response.status_code == 401
    assert "missing" in response.json()["detail"].lower()


def test_health_endpoint():
    response = TestClient(api_module.app).get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}
