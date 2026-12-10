import hashlib
import json
from io import BytesIO
from pathlib import Path

import numpy as np

from settings import DATA, EMBEDDING_MODEL


def describe_index(directory, chunks, vectors):
    return {
        "directory": directory,
        "model": EMBEDDING_MODEL,
        "chunks_sha256": hashlib.sha256(chunks.replace(b"\r\n", b"\n")).hexdigest(),
        "vectors_sha256": hashlib.sha256(vectors).hexdigest(),
    }


def load_index(data=DATA):
    manifest_path = data / "active-index.json"
    if not manifest_path.exists():
        manifest_path = data / "index-manifest.json"
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    directory = Path(manifest["directory"])
    if directory.is_absolute() or ".." in directory.parts:
        raise ValueError(f"Invalid index directory in {manifest_path}")
    chunks_path = data / directory / "chunks.jsonl"
    vectors_path = data / directory / "vectors.npy"
    chunks_bytes = chunks_path.read_bytes()
    vectors_bytes = vectors_path.read_bytes()
    if manifest != describe_index(manifest["directory"], chunks_bytes, vectors_bytes):
        raise ValueError(f"Index files or model do not match {manifest_path}")
    chunks = [json.loads(line) for line in chunks_bytes.splitlines()]
    # Read the same bytes whose checksum was validated.
    vectors = np.load(BytesIO(vectors_bytes), allow_pickle=False)
    if vectors.ndim != 2 or not chunks or vectors.shape[0] != len(chunks):
        raise ValueError(f"Invalid passage and vector counts in {manifest_path}")
    return chunks, vectors
