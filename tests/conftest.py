"""Fixtures partagées pour les tests N0 et N1."""
import json
import sys
from pathlib import Path

import pytest

# Ajouter src/ au path pour importer les modules
HACKATHON = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HACKATHON / "src"))

from settings import QUESTIONS, SOURCES


@pytest.fixture(scope="session")
def sources_dir():
    """Répertoire des sources."""
    return SOURCES


@pytest.fixture(scope="session")
def questions_ref():
    """Charge les 20 questions de référence."""
    with QUESTIONS.open(encoding="utf-8") as f:
        return json.load(f)


@pytest.fixture(scope="session")
def llm_client():
    """Client LLM configuré depuis .env."""
    from llm import MODEL, create_client

    with create_client() as client:
        yield client, MODEL


@pytest.fixture(scope="session")
def search_fn():
    """Fonction de recherche du RAG."""
    from search import search
    return search
