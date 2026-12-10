#!/usr/bin/env python3
"""
Script de comparaison des résultats de recherche avant/après modification.
Usage: python scripts/compare_search.py <fichier_sortie.json>
"""

import json
import sys
from pathlib import Path

# Ajouter src/ au path
sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

from search import search

# Charger les questions de référence
questions_ref_path = Path("/var/hackaton/questions_reference_20.json")
with open(questions_ref_path, encoding="utf-8") as f:
    questions_ref = json.load(f)

# Questions supplémentaires
questions_sup = [
    "Quelle est la recette des lasagnes bolognaises ?",
    "Quelle est la météo à Paris aujourd'hui ?",
    "Comment régler les freins ?"
]

# Combiner toutes les questions
toutes_questions = [q["question"] for q in questions_ref] + questions_sup

# Résultat
resultats = {}

print(f"Analyse de {len(toutes_questions)} questions...")
for i, question in enumerate(toutes_questions, 1):
    print(f"  [{i}/{len(toutes_questions)}] {question[:60]}...")
    rep = search(question, k=5)
    
    # Extraire les résultats
    resultats[question] = {
        "resultats": [
            {"fichier": r["fichier"], "score": r["score"]}
            for r in rep.get("resultats", [])
        ],
        "message": rep.get("message"),
        "ambigu": rep.get("ambigu")
    }

# Sauvegarder
output_path = Path(sys.argv[1])
with open(output_path, "w", encoding="utf-8") as f:
    json.dump(resultats, f, indent=2, ensure_ascii=False)

print(f"\nRésultats sauvegardés dans: {output_path}")