"""FastAPI entry point for the secure knowledge assistant."""

from contextlib import asynccontextmanager

from fastapi import FastAPI, Header, HTTPException
from pydantic import BaseModel
import chromadb

from app import config
from app.agent import KnowledgeAgent
from app.auth.keys import Unauthorized
from app.ingest.indexer import build_index


class AskRequest(BaseModel):
    question: str


class AskResponse(BaseModel):
    answer: str
    citations: list[str]


_agent: KnowledgeAgent | None = None


def ensure_index() -> None:
    client = chromadb.PersistentClient(path=str(config.CHROMA_DIR))
    existing = {collection.name for collection in client.list_collections()}
    if config.COLLECTION_NAME not in existing:
        build_index()


@asynccontextmanager
async def lifespan(_: FastAPI):
    ensure_index()
    yield


app = FastAPI(title="Secure Knowledge Assistant", lifespan=lifespan)


def get_agent() -> KnowledgeAgent:
    global _agent
    if _agent is None:
        _agent = KnowledgeAgent()
    return _agent


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.post("/ask", response_model=AskResponse)
def ask(request: AskRequest, x_api_key: str | None = Header(default=None)) -> AskResponse:
    question = request.question.strip()
    if not question:
        return AskResponse(answer="I don't know.", citations=[])

    try:
        response = get_agent().ask(question=question, api_key=x_api_key)
    except Unauthorized:
        raise HTTPException(
            status_code=401,
            detail="A missing, invalid or revoked API key was supplied.",
        )

    return AskResponse(answer=response.answer, citations=list(response.citations))
