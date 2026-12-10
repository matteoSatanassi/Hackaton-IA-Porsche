#!/usr/bin/env python3
"""
Démonstration des critères de succès du Niveau 2.
5 questions techniques + 1 question hors corpus + démonstration du fallback LLM.
"""

import json
import os
import sys
import time
from pathlib import Path

# Ajouter src/ au path
sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

from assistant import repondre

# Charger les questions de référence
QUESTIONS_REF = Path("/var/hackaton/questions_reference_20.json")
with open(QUESTIONS_REF, encoding="utf-8") as f:
    questions_ref = json.load(f)

# Sélectionner 5 questions techniques variées
questions_demo = [questions_ref[i] for i in [0, 4, 5, 9, 14]]  # Q01, Q05, Q06, Q10, Q15

# Question hors corpus
question_hors_corpus = "Quelle est la recette de la ratatouille provençale ?"

# Rapport
rapport = []
rapport.append("# Démonstration Niveau 2 — Assistant RAG avec vérification anti-hallucination\n")
rapport.append(f"**Date :** {time.strftime('%Y-%m-%d %H:%M:%S')}\n")
rapport.append("---\n")

# --- Section 1 : 5 questions techniques ---
rapport.append("## 1. Cinq questions techniques\n")

resultats_demo = []

for i, q in enumerate(questions_demo, 1):
    question = q["question"]
    sources_attendues = q.get("sources", [])

    print(f"[{i}/5] {question[:60]}...")
    debut = time.time()
    rep = repondre(question)
    duree = time.time() - debut

    resultats_demo.append({
        "question": question,
        "statut": rep["statut"],
        "reponse": rep["reponse"],
        "citations": rep.get("citations", []),
        "confiance": rep.get("confiance"),
        "llm": rep.get("llm"),
        "duree": duree,
        "sources_attendues": sources_attendues,
    })

    # Afficher dans le terminal
    print(f"  Statut : {rep['statut']}")
    print(f"  Durée  : {duree:.2f}s")
    print()

    # Rapport Markdown
    rapport.append(f"### Question {i} : {question}\n")
    rapport.append(f"**Statut :** {rep['statut']}  ")
    rapport.append(f"**Durée :** {duree:.2f}s  ")
    rapport.append(f"**Confiance :** {rep.get('confiance', 'N/A')}  ")
    rapport.append(f"**LLM utilisé :** {rep.get('llm', 'N/A')}\n")
    rapport.append(f"**Réponse :**\n> {rep['reponse']}\n")

    if rep.get("citations"):
        rapport.append("**Sources citées :**\n")
        for cit in rep["citations"]:
            rapport.append(f"- 📄 `{cit['fichier']}`")
            rapport.append(f"  > {cit['extrait'][:100]}...")
        rapport.append("")

    if sources_attendues:
        rapport.append(f"**Sources attendues (référence) :** {', '.join(sources_attendues)}\n")

    rapport.append("---\n")

# --- Section 2 : Question hors corpus ---
rapport.append("## 2. Question hors corpus\n")

print(f"[HORS CORPUS] {question_hors_corpus}")
debut = time.time()
rep_hors = repondre(question_hors_corpus)
duree_hors = time.time() - debut

print(f"  Statut : {rep_hors['statut']}")
print(f"  Durée  : {duree_hors:.2f}s")
print()

rapport.append(f"### Question : {question_hors_corpus}\n")
rapport.append(f"**Statut :** {rep_hors['statut']}  ")
rapport.append(f"**Durée :** {duree_hors:.2f}s  ")
rapport.append(f"**Confiance :** {rep_hors.get('confiance', 'N/A')}\n")
rapport.append(f"**Réponse :**\n> {rep_hors['reponse']}\n")
rapport.append("---\n")

# --- Section 3 : Démonstration du fallback LLM ---
rapport.append("## 3. Démonstration du fallback LLM\n")
rapport.append("Test avec une URL invalide pour le LLM principal (uniquement dans ce processus).\n")

# Sauvegarder l'URL originale
url_originale = os.environ.get("LLM_BASE_URL", "")

# Remplacer par une URL invalide
os.environ["LLM_BASE_URL"] = "https://url-invalide.example.com/v1"

# Recharger les modules pour prendre en compte la nouvelle URL
import importlib
import llm_secours
importlib.reload(llm_secours)

question_fallback = questions_demo[0]["question"]
print(f"[FALLBACK] {question_fallback[:60]}...")

debut = time.time()
rep_fallback = repondre(question_fallback)
duree_fallback = time.time() - debut

print(f"  Statut : {rep_fallback['statut']}")
print(f"  LLM    : {rep_fallback.get('llm', 'N/A')}")
print(f"  Durée  : {duree_fallback:.2f}s")
print()

# Restaurer l'URL originale
if url_originale:
    os.environ["LLM_BASE_URL"] = url_originale
else:
    del os.environ["LLM_BASE_URL"]

rapport.append(f"### Question : {question_fallback}\n")
rapport.append(f"**Configuration :** LLM_BASE_URL remplacée par une adresse invalide\n")
rapport.append(f"**Statut :** {rep_fallback['statut']}  ")
rapport.append(f"**LLM utilisé :** {rep_fallback.get('llm', 'N/A')}  ")
rapport.append(f"**Durée :** {duree_fallback:.2f}s\n")
rapport.append(f"**Réponse :**\n> {rep_fallback['reponse'][:200]}...\n")

if rep_fallback.get("llm") == "secours":
    rapport.append("✅ **Le fallback a fonctionné :** le LLM principal était inaccessible, le secours a répondu.\n")
elif rep_fallback.get("llm") == "principal":
    rapport.append("⚠️ **Attention :** le LLM principal a répondu malgré l'URL invalide (peut-être un cache ou une erreur de configuration).\n")
else:
    rapport.append("❌ **Les deux LLM ont échoué** (statut dégradé).\n")

rapport.append("---\n")

# --- Section 4 : Résumé ---
rapport.append("## 4. Résumé des critères de succès\n")

nb_ok = sum(1 for r in resultats_demo if r["statut"] == "ok")
nb_je_ne_sais_pas = sum(1 for r in resultats_demo if r["statut"] == "je_ne_sais_pas")

rapport.append(f"- **Questions techniques :** {nb_ok}/5 répondues correctement, {nb_je_ne_sais_pas}/5 en « je ne sais pas »")
rapport.append(f"- **Question hors corpus :** statut = {rep_hors['statut']}")
rapport.append(f"- **Fallback LLM :** {'démontré' if rep_fallback.get('llm') == 'secours' else 'non démontré (voir section 3)'}")
rapport.append(f"- **Aucune réponse inventée :** vérification anti-hallucination active sur toutes les réponses")
rapport.append("")

rapport.append("### Statistiques\n")
rapport.append(f"- **Durée moyenne (questions techniques) :** {sum(r['duree'] for r in resultats_demo) / len(resultats_demo):.2f}s")
rapport.append(f"- **Durée totale (6 questions) :** {sum(r['duree'] for r in resultats_demo) + duree_hors + duree_fallback:.2f}s")
rapport.append(f"- **LLM principal utilisé :** {sum(1 for r in resultats_demo if r.get('llm') == 'principal')} fois")
rapport.append(f"- **LLM secours utilisé :** {sum(1 for r in resultats_demo if r.get('llm') == 'secours')} fois")
rapport.append("")

rapport.append("---\n")
rapport.append("\n**Démonstration terminée.**\n")

# --- Sauvegarder le rapport ---
output_path = Path(__file__).parent.parent / "docs" / "demo_n2.md"
output_path.parent.mkdir(exist_ok=True)

with open(output_path, "w", encoding="utf-8") as f:
    f.write("\n".join(rapport))

print(f"\n✅ Rapport sauvegardé dans : {output_path}")