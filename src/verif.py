"""
Contrôle anti-hallucination APRÈS le LLM.
Vérifie que les citations et les nombres proviennent bien des documents fournis.
"""

import json
import re


def _normaliser(texte: str) -> str:
    """Normalise un texte pour la comparaison : minuscules, espaces, ponctuation Markdown."""
    # Retirer les marqueurs Markdown (**, *, _, `, etc.)
    texte = re.sub(r"[*_`#]", "", texte)
    # Normaliser les espaces
    texte = re.sub(r"\s+", " ", texte)
    # Minuscules
    return texte.lower().strip()


def extraire_json(reponse_llm: str) -> dict | None:
    """
    Extrait le JSON de la réponse du LLM (peut y avoir du texte autour).
    Retourne None si impossible.
    """
    # Essayer de trouver un bloc JSON dans la réponse
    # Chercher le premier { et le dernier }
    debut = reponse_llm.find("{")
    fin = reponse_llm.rfind("}")

    if debut == -1 or fin == -1 or fin <= debut:
        return None

    json_str = reponse_llm[debut : fin + 1]

    try:
        return json.loads(json_str)
    except json.JSONDecodeError:
        return None


def verifier_citations(citations: list, resultats: list) -> tuple[bool, list]:
    """
    Vérifie que chaque citation vient d'un fichier présent dans les résultats
    et que l'extrait se retrouve dans le texte de ce fichier.

    Returns:
        (toutes_valides, citations_valides)
    """
    if not citations:
        return False, []

    # Indexer les résultats par fichier
    docs_par_fichier = {r["fichier"]: r["texte"] for r in resultats}

    citations_valides = []

    for cit in citations:
        fichier = cit.get("fichier", "")
        extrait = cit.get("extrait", "")

        if not fichier or not extrait:
            continue

        # Le fichier doit être dans les résultats
        if fichier not in docs_par_fichier:
            continue

        # L'extrait doit se retrouver dans le texte (après normalisation)
        texte_normalise = _normaliser(docs_par_fichier[fichier])
        extrait_normalise = _normaliser(extrait)

        if extrait_normalise in texte_normalise:
            citations_valides.append(cit)

    return len(citations_valides) > 0, citations_valides


def verifier_nombres(reponse: str, resultats: list) -> tuple[bool, list]:
    """
    Vérifie que chaque nombre présent dans la réponse apparaît dans au moins
    un des documents fournis.

    Ignore la numérotation d'étapes (« 1. », « 2. », etc.).

    Returns:
        (tous_nombres_valides, nombres_manquants)
    """
    # Extraire tous les nombres de la réponse (entiers et décimaux)
    nombres_reponse = set(re.findall(r"\b\d+(?:[.,]\d+)?\b", reponse))

    # Retirer la numérotation d'étapes (1. 2. 3. en début de ligne)
    lignes = reponse.split("\n")
    for ligne in lignes:
        # Si la ligne commence par "N. " ou "N) ", retirer ce préfixe
        match = re.match(r"^\s*\d+[.)]\s+", ligne)
        if match:
            prefixe = match.group(0)
            nombre_prefixe = re.findall(r"\b\d+(?:[.,]\d+)?\b", prefixe)
            for n in nombre_prefixe:
                nombres_reponse.discard(n)

    if not nombres_reponse:
        return True, []

    # Concaténer tous les textes des documents
    tous_textes = " ".join(r["texte"] for r in resultats)
    nombres_docs = set(re.findall(r"\b\d+(?:[.,]\d+)?\b", tous_textes))

    # Trouver les nombres manquants
    nombres_manquants = nombres_reponse - nombres_docs

    return len(nombres_manquants) == 0, list(nombres_manquants)


def verifier(reponse_llm: str, resultats: list) -> tuple[bool, str, dict | None]:
    """
    Vérification complète anti-hallucination.

    Args:
        reponse_llm: la réponse brute du LLM
        resultats: les résultats RAG utilisés

    Returns:
        (accepte, raison, json_extrait)
    """
    # 1. Extraire le JSON
    data = extraire_json(reponse_llm)
    if data is None:
        return False, "JSON invalide ou absent de la réponse LLM", None

    # 2. Vérifier les citations
    citations = data.get("citations", [])
    citations_valides, citations_ok = verifier_citations(citations, resultats)

    if not citations_ok:
        return False, "Aucune citation valide trouvée dans les documents", data

    # 3. Vérifier les nombres
    reponse_texte = data.get("reponse", "")
    nombres_ok, nombres_manquants = verifier_nombres(reponse_texte, resultats)

    if not nombres_ok:
        return False, f"Nombres inventés détectés : {nombres_manquants}", data

    # 4. Accepté
    return True, "Vérification réussie", data