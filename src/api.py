from fastapi import FastAPI
from journal import installer_journal
from search import search

app = FastAPI(title="ECR RAG")
installer_journal(app, "rag")

@app.get("/health")
def health():
    return {"status": "ok"}

@app.get("/search")
def route_search(q: str, k: int = 5, categorie: str | None = None, voiture: str | None = None):
    return search(q, k, categorie, voiture)
