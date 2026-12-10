#!/usr/bin/env python3
"""
Calibration du SEUIL_CONFIANCE pour l'assistant Niveau 2.
Appelle le RAG pour chaque question de référence + 3 questions hors corpus,
et affiche le score du premier résultat.
"""

import json
import httpx
from pathlib import Path

RAG_URL = "http://localhost:8000"
QUESTIONS_REF = Path("/var/hackaton/questions_reference_20.json")

# Questions hors corpus
HORS_CORPUS = [
    "Quelle est la météo à Paris aujourd'hui ?",
    "Quelle est la recette des lasagnes bolognaises ?",
    "Qui a gagné la Coupe du monde 2018 ?",
]


def main():
    # Charger les questions de référence
    with open(QUESTIONS_REF, encoding="utf-8") as f:
        questions = json.load(f)

    print("=" * 70)
    print("CALIBRATION DU SEUIL DE CONFIANCE")
    print("=" * 70)
    print()

    scores = []

    # Questions de référence
    print("--- QUESTIONS DE RÉFÉRENCE (20) ---")
    print(f"{'ID':<5} {'Score':<8} {'Question'}")
    print("-" * 70)

    for q in questions:
        question = q["question"]
        try:
            resp = httpx.get(f"{RAG_URL}/search", params={"q": question, "k": 1}, timeout=10)
            data = resp.json()
            resultats = data.get("resultats", [])
            if resultats:
                score = resultats[0]["score"]
                scores.append(score)
                print(f"{q['id']:<5} {score:<8.3f} {question[:50]}")
            else:
                print(f"{q['id']:<5} {'AUCUN':<8} {question[:50]}")
        except Exception as e:
            print(f"{q['id']:<5} {'ERREUR':<8} {question[:50]} — {e}")

    print()

    # Questions hors corpus
    print("--- QUESTIONS HORS CORPUS (3) ---")
    print(f"{'#':<5} {'Score':<8} {'Question'}")
    print("-" * 70)

    for i, question in enumerate(HORS_CORPUS, 1):
        try:
            resp = httpx.get(f"{RAG_URL}/search", params={"q": question, "k": 1}, timeout=10)
            data = resp.json()
            resultats = data.get("resultats", [])
            if resultats:
                score = resultats[0]["score"]
                scores.append(score)
                print(f"{i:<5} {score:<8.3f} {question[:50]}")
            else:
                print(f"{i:<5} {'AUCUN':<8} {question[:50]}")
        except Exception as e:
            print(f"{i:<5} {'ERREUR':<8} {question[:50]} — {e}")

    print()
    print("=" * 70)
    print("ANALYSE")
    print("=" * 70)

    if scores:
        print(f"Nombre de scores collectés : {len(scores)}")
        print(f"Score minimum    : {min(scores):.3f}")
        print(f"Score maximum    : {max(scores):.3f}")
        print(f"Score moyen      : {sum(scores)/len(scores):.3f}")

        # Trier les scores
        scores_tries = sorted(scores)
        print(f"Médiane          : {scores_tries[len(scores_tries)//2]:.3f}")

        # Afficher la distribution
        print()
        print("Distribution des scores :")
        for s in scores_tries:
            print(f"  {s:.3f}")

        # Proposition de seuil
        print()
        print("=" * 70)
        print("PROPOSITION DE SEUIL_CONFIANCE")
        print("=" * 70)
        print()
        print("Le seuil doit être:")
        print("  - Assez BAS pour ne pas bloquer les questions légitimes")
        print("  - Assez HAUT pour filtrer les questions hors corpus")
        print()
        print("Regarde les scores des questions hors corpus (3 dernières)")
        print("et choisis un seuil juste au-dessus du score le plus élevé")
        print("parmi celles-ci, mais en dessous du score le plus bas")
        print("parmi les questions légitimes.")
        print()
        print("⚠️  Ce script ne modifie PAS .env — c'est à toi de décider.")
    else:
        print("Aucun score collecté. Vérifie que le RAG tourne sur le port 8000.")


if __name__ == "__main__":
    main()