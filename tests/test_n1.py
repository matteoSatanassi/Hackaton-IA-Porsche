"""Tests N1 — Validation RAG."""
import pytest

from meta import VOITURES


def test_recall_at_5(questions_ref, search_fn):
    """Pour les 20 questions de référence, recall@5 >= 17/20."""
    hits = 0
    total = len(questions_ref)
    
    for q in questions_ref:
        question = q["question"]
        expected_sources = set(q.get("sources", []))
        
        if not expected_sources:
            continue
        
        result = search_fn(question, k=5)
        results = result.get("resultats", [])
        found_sources = {r["fichier"] for r in results}
        
        # Au moins une source attendue dans les 5 résultats
        if found_sources & expected_sources:
            hits += 1
            rank = next(i for i, r in enumerate(results, 1) if r["fichier"] in expected_sources)
            print(f"[OK]   {q['id']} (rang {rank}): {question[:60]}")
        else:
            print(f"[MISS] {q['id']}: {question[:60]}")
            print(f"       Attendu : {expected_sources}")
            print(f"       Trouvé : {found_sources}")
    
    recall = hits / total
    print(f"\nRecall@5 : {hits}/{total} ({recall:.1%})")
    
    if recall < 0.85:  # 17/20 = 85%
        pytest.fail(f"[FAIL] Recall@5 insuffisant : {hits}/{total} (min 17/20)")


def test_resultats_contiennent_fichier_section(questions_ref, search_fn):
    """Chaque résultat contient fichier + section."""
    for q in questions_ref[:5]:  # Test sur 5 questions pour rapidité
        question = q["question"]
        result = search_fn(question, k=3)
        
        for r in result.get("resultats", []):
            if "fichier" not in r:
                pytest.fail(f"[FAIL] Résultat sans 'fichier' : {r}")
            if "section" not in r:
                pytest.fail(f"[FAIL] Résultat sans 'section' : {r}")
        
        print(f"[OK] {q['id']}: {len(result.get('resultats', []))} résultats avec fichier+section")


def test_cas_limite_sans_reponse(search_fn):
    """Question sans réponse dans le corpus → message 'aucun résultat'."""
    question = "Quelle est la recette des lasagnes bolognaises ?"
    result = search_fn(question, k=5)
    
    if result.get("resultats"):
        pytest.fail(f"[FAIL] Devrait retourner 0 résultat, obtenu {len(result['resultats'])}")
    
    if "aucun résultat" not in result.get("message", "").lower():
        pytest.fail(f"[FAIL] Message attendu 'aucun résultat', obtenu : {result.get('message')}")
    
    print(f"[OK] Question sans réponse → message correct")


def test_cas_limite_question_ambigue(search_fn):
    """Question ambiguë (voiture non précisée) → demande précision."""
    question = "Comment régler les freins ?"
    result = search_fn(question, k=5)
    
    results = result.get("resultats", [])
    assert results, "La question ambiguë doit retourner des passages"
    voitures = {r["voiture"] for r in results if r["voiture"] in VOITURES}
    if len(voitures) > 1:
        assert result.get("ambigu"), f"Précision attendue pour les véhicules {voitures}"


def test_remplacement_plaquettes_mistral(search_fn):
    result = search_fn("Comment régler les freins de la Mistral ?", k=5, voiture="Mistral")
    assert any(
        row["fichier"] == "remplacement_plaquettes_procedure.md"
        and "remplacement des plaquettes" in row["texte"].casefold()
        for row in result.get("resultats", [])
    )


def test_cas_limite_hors_corpus(search_fn):
    """Question hors-corpus → refus propre."""
    question = "Quelle est la météo à Paris aujourd'hui ?"
    result = search_fn(question, k=5)
    
    # Soit 0 résultat, soit message explicite
    if result.get("resultats"):
        # Si résultats, vérifier que le message indique un manque de pertinence
        if "aucun résultat" not in result.get("message", "").lower():
            pytest.fail(f"[FAIL] Devrait signaler hors-corpus, obtenu : {result}")
    else:
        print(f"[OK] Hors-corpus → 0 résultat")
