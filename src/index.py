import json, numpy as np
from sentence_transformers import SentenceTransformer

EMB = "sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2"

chunks = [json.loads(l) for l in open("data/chunks.jsonl", encoding="utf-8")]
modele = SentenceTransformer(EMB)
V = modele.encode([c["texte_index"] for c in chunks],
                  normalize_embeddings=True, show_progress_bar=True)
np.save("data/vectors.npy", V)
print(f"Index : {V.shape[0]} chunks, {V.shape[1]} dimensions")