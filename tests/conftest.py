"""Fixtures partagées pour les tests N0 et N1."""
import json
import os
import sys
from pathlib import Path

import pytest

# Ajouter src/ au path pour importer les modules
# NOUVEAU : chemin calcule a partir de ce fichier -> les tests marchent quel que soit le dossier du clone
HACKATHON = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HACKATHON / "src"))

# Changer le répertoire de travail pour que data/ soit trouvé
os.chdir(HACKATHON)

# Chemins
SOURCES = Path("/var/hackaton/sources")
QUESTIONS_REF = Path("/var/hackaton/questions_reference_20.json")
APIKEY = Path("/home/coder/apikey.json")


@pytest.fixture(scope="session")
def sources_dir():
    """Répertoire des sources."""
    return SOURCES


@pytest.fixture(scope="session")
def questions_ref():
    """Charge les 20 questions de référence."""
    with open(QUESTIONS_REF, encoding="utf-8") as f:
        return json.load(f)


@pytest.fixture(scope="session")
def llm_client():
    """Client LLM configuré depuis .env."""
    from dotenv import load_dotenv
    load_dotenv(HACKATHON / ".env")
    
    from llm import client, MODEL
    return client, MODEL


@pytest.fixture(scope="session")
def search_fn():
    """Fonction de recherche du RAG."""
    from search import search
    return search