from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def test_health():
    assert client.get("/health").json() == {"status": "ok"}


def test_chat_requires_token():
    assert client.post("/chat", json={"message": "hi"}).status_code == 401
