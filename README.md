# Hackathon IA & Automobile — RAG ECR

RAG opérationnel sur corpus technique automobile (131 documents).

## Lancer l'API

```bash
source ../ecr-rag/.venv/bin/activate
python3 src/api.py
```

API disponible sur `http://localhost:8000`

## Lancer les tests

```bash
pytest tests/ -v -s
```

**Résultat :** 9/9 tests passés (N0 + N1)

## Recall@5

**17/20 (85%)** sur les 20 questions de référence.

Cas limites gérés : question sans réponse, ambiguïté véhicule, hors-corpus.