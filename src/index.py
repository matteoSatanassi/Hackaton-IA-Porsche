import json
import os
from tempfile import NamedTemporaryFile, mkdtemp
from pathlib import Path

import numpy as np
from sentence_transformers import SentenceTransformer

from index_files import describe_index
from settings import DATA, EMBEDDING_MODEL


def main():
    pending = DATA / "pending-chunks.jsonl"
    chunks_bytes = (pending if pending.exists() else DATA / "chunks.jsonl").read_bytes()
    chunks = [json.loads(line) for line in chunks_bytes.splitlines()]
    if not chunks:
        raise ValueError("No passages to index")
    model = SentenceTransformer(EMBEDDING_MODEL)
    vectors = model.encode(
        [chunk["texte_index"] for chunk in chunks],
        normalize_embeddings=True,
        show_progress_bar=True,
    )
    if vectors.ndim != 2 or vectors.shape[0] != len(chunks):
        raise ValueError("The encoder must produce one vector per passage")
    generations = DATA / "indexes"
    generations.mkdir(exist_ok=True)
    directory = Path(mkdtemp(dir=generations))
    (directory / "chunks.jsonl").write_bytes(chunks_bytes)
    vectors_path = directory / "vectors.npy"
    np.save(vectors_path, vectors)
    manifest = describe_index(
        directory.relative_to(DATA).as_posix(), chunks_bytes, vectors_path.read_bytes(),
    )
    with NamedTemporaryFile(mode="w", encoding="utf-8", dir=DATA, delete=False) as pointer:
        json.dump(manifest, pointer)
    os.replace(pointer.name, DATA / "active-index.json")
    print(f"Index : {vectors.shape[0]} chunks, {vectors.shape[1]} dimensions")


if __name__ == "__main__":
    main()
