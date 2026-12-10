"""
API FastAPI pour l'assistant RAG Niveau 2.
Lancement : python -m uvicorn app:app --app-dir src --port 3000
"""

from fastapi import FastAPI, Request
from pydantic import BaseModel
from assistant import repondre
from journal import installer_journal

app = FastAPI(title="Assistant RAG Niveau 2")
installer_journal(app, "assistant")


class QuestionRequest(BaseModel):
    question: str


@app.get("/health")
def health():
    return {"status": "ok"}


@app.post("/ask")
def ask(req: QuestionRequest, request: Request):
    """Pose une question et reçoit une réponse sourcée."""
    resultat = repondre(req.question)
    request.state.resultat = {"answer_status": resultat["statut"], "llm": resultat["llm"]}
    return resultat
