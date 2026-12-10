import os
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA = Path(os.environ.get("RAG_DATA_DIR", ROOT / "data")).resolve()
DEFAULT_SOURCES = Path("/var/hackaton/sources")
ALTERNATE_SOURCES = Path("/var/hackathon/sources")
SOURCES = Path(os.environ.get(
    "HACKATHON_SOURCES_DIR",
    DEFAULT_SOURCES if DEFAULT_SOURCES.exists() or not ALTERNATE_SOURCES.exists()
    else ALTERNATE_SOURCES,
))
QUESTIONS = Path(os.environ.get(
    "HACKATHON_QUESTIONS_FILE", SOURCES.parent / "questions_reference_20.json",
))
EMBEDDING_MODEL = "sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2"
