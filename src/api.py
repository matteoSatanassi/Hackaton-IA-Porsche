from fastapi import FastAPI
from search import search

app = FastAPI(title="ECR RAG")

@app.get("/health")
def health():
    return {"status": "ok"}

@app.get("/search")
def route_search(q: str, k: int = 5, categorie: str | None = None, voiture: str | None = None):
    return search(q, k, categorie, voiture)