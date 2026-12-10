"""
API FastAPI pour l'assistant RAG Niveau 2.
Lancement : python -m uvicorn app:app --app-dir src --port 3000
"""

from fastapi import FastAPI
from pydantic import BaseModel
from assistant import repondre

app = FastAPI(title="Assistant RAG Niveau 2")


class QuestionRequest(BaseModel):
    question: str


@app.get("/health")
def health():
    return {"status": "ok"}


@app.post("/ask")
def ask(req: QuestionRequest):
    """Pose une question et reçoit une réponse sourcée."""
    return repondre(req.question)