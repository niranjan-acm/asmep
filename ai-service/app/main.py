from fastapi import FastAPI, Header, HTTPException
from pydantic import BaseModel

from app.agents.orchestrator import run
from app.clients.django_client import DjangoClient

app = FastAPI(title="Company Platform AI service")


class ChatRequest(BaseModel):
    message: str
    conversation_id: str | None = None


@app.get("/health")
async def health() -> dict:
    return {"status": "ok"}


@app.post("/chat")
async def chat(req: ChatRequest, authorization: str = Header(default="")) -> dict:
    if not authorization.lower().startswith("bearer "):
        raise HTTPException(status_code=401, detail="Missing bearer token")
    client = DjangoClient(authorization.split(" ", 1)[1])
    try:
        return await run(req.message, client)
    finally:
        await client.aclose()
