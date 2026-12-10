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


def test_top1_top3(questions_ref, search_fn):
    """Mesure plus exigeante que le recall@5 : bonne source en 1re position et dans le top 3."""
    top1 = top3 = 0
    for q in questions_ref:
        fichiers = [r["fichier"] for r in search_fn(q["question"], k=5).get("resultats", [])]
        top1 += bool(fichiers) and fichiers[0] in q["sources"]
        top3 += any(f in q["sources"] for f in fichiers[:3])
    print(f"\nTop 1 : {top1}/{len(questions_ref)}   Top 3 : {top3}/{len(questions_ref)}")


def test_ambiguite_stricte(search_fn):
    """La pression des pneus depend de la voiture : sans voiture, l'ambiguite DOIT etre signalee."""
    result = search_fn("Quelle pression pour les pneus ?", k=5)
    if "ambigu" not in result:
        pytest.fail(f"[FAIL] Ambiguite non detectee : {[r['voiture'] for r in result.get('resultats', [])]}")
    print(f"[OK] {result['ambigu']}")


def test_revision_recente_avant_ancienne(search_fn):
    """La rev. C de la purge des freins doit passer devant la rev. B (remplacee)."""
    fichiers = [r["fichier"] for r in search_fn("Quel liquide de frein et quelle périodicité de purge pour la Mistral ?", k=5)["resultats"]]
    if "purge_freins_Mistral_revC.pdf" not in fichiers:
        pytest.fail(f"[FAIL] revC absente : {fichiers}")
    if "purge_freins_Mistral_revB.pdf" in fichiers and fichiers.index("purge_freins_Mistral_revB.pdf") < fichiers.index("purge_freins_Mistral_revC.pdf"):
        pytest.fail(f"[FAIL] revB classee avant revC : {fichiers}")
    print(f"[OK] revC avant revB : {fichiers}")


def test_brouillon_apres_procedure_officielle(search_fn):
    """Le brouillon '120 N.m ??' ne doit pas passer devant la procedure officielle (140 N.m)."""
    fichiers = [r["fichier"] for r in search_fn("Quel est le couple de serrage des écrous de roue de la Mistral ?", k=5)["resultats"]]
    officiel = [f for f in ("changement_roues_procedure.html", "couples_serrage_suspension_M26.md") if f in fichiers]
    if not officiel:
        pytest.fail(f"[FAIL] procedure officielle absente : {fichiers}")
    if "brouillon_notes_changement_roue.md" in fichiers and fichiers.index("brouillon_notes_changement_roue.md") < fichiers.index(officiel[0]):
        pytest.fail(f"[FAIL] brouillon avant la procedure officielle : {fichiers}")
    print(f"[OK] procedure officielle avant le brouillon : {fichiers}")


def test_documents_hors_sujet_ecartes(search_fn):
    """Les leurres (menu, hotel...) ne doivent pas sortir sans filtre explicite."""
    result = search_fn("Quel est le menu du traiteur pour l'équipe ?", k=5)
    hors = [r["fichier"] for r in result.get("resultats", []) if r["categorie"] == "hors_sujet"]
    if hors:
        pytest.fail(f"[FAIL] documents hors sujet renvoyes : {hors}")
    print("[OK] aucun document hors sujet sans filtre")
