"""
Assistant RAG Niveau 2 : question → RAG → LLM → vérification → réponse sourcée.
"""

import os
import httpx
from dotenv import load_dotenv

from prompt import construire_messages
from llm_secours import chat
from verif import verifier

load_dotenv()

RAG_URL = os.environ.get("RAG_URL", "http://localhost:8000")
SEUIL_CONFIANCE = float(os.environ.get("SEUIL_CONFIANCE", "0.40"))


def repondre(question: str, voiture: str | None = None, categorie: str | None = None) -> dict:
    """
    Traite une question de bout en bout.

    Returns:
        {
            "statut": "ok" | "je_ne_sais_pas" | "ambigu" | "erreur" | "degrade",
            "reponse": str,
            "citations": list,
            "passages": list,
            "confiance": float | None,
            "llm": str | None
        }
    """
    resultat = {
        "statut": "erreur",
        "reponse": "",
        "citations": [],
        "passages": [],
        "confiance": None,
        "llm": None,
    }

    # --- a. Appel au RAG ---
    try:
        resp = httpx.get(f"{RAG_URL}/search", params={"q": question, "k": 5, "voiture": voiture, "categorie": categorie}, timeout=30)
        resp.raise_for_status()
        data_rag = resp.json()
    except Exception as e:
        resultat["reponse"] = f"Le service RAG est injoignable : {e}"
        return resultat

    resultats = data_rag.get("resultats", [])
    resultat["passages"] = resultats

    # --- b. RAG vide ---
    if not resultats:
        resultat["statut"] = "je_ne_sais_pas"
        resultat["reponse"] = "Je ne sais pas sur la base des documents fournis."
        return resultat

    # --- c. Question ambiguë ---
    if "ambigu" in data_rag:
        resultat["statut"] = "ambigu"
        resultat["reponse"] = data_rag["ambigu"]
        return resultat

    # --- d. Score trop faible ---
    score_max = resultats[0].get("score", 0)
    resultat["confiance"] = score_max

    if score_max < SEUIL_CONFIANCE:
        resultat["statut"] = "je_ne_sais_pas"
        resultat["reponse"] = (
            f"Score de pertinence trop faible ({score_max:.3f} < {SEUIL_CONFIANCE}). "
            "Je ne sais pas répondre avec certitude."
        )
        return resultat

    # --- e. Appel au LLM ---
    try:
        messages = construire_messages(question, resultats)
        texte_llm, nom_llm = chat(messages)
        resultat["llm"] = nom_llm
    except RuntimeError as e:
        # Les deux LLM ont échoué
        erreur = str(e)
        if "TIMEOUT" in erreur:
            cause = "timeout"
        elif "QUOTA" in erreur:
            cause = "quota dépassé"
        else:
            cause = erreur
        resultat["statut"] = "degrade"
        resultat["reponse"] = f"Les services LLM sont indisponibles ({cause}). Voici les passages trouvés :"
        return resultat

    # --- Vérification anti-hallucination ---
    accepte, raison, data_json = verifier(texte_llm, resultats)

    if not accepte:
        resultat["statut"] = "je_ne_sais_pas"
        resultat["reponse"] = f"Réponse refusée par la vérification : {raison}"
        return resultat

    # --- Succès ---
    resultat["statut"] = data_json.get("statut", "ok")
    resultat["reponse"] = data_json.get("reponse", "")
    resultat["citations"] = data_json.get("citations", [])
    return resultat


def afficher_reponse(rep: dict):
    """Affiche une réponse de manière lisible dans le terminal."""
    print(f"\n{'='*60}")
    print(f"STATUT : {rep['statut']}")
    print(f"{'='*60}")
    print(f"\n{rep['reponse']}")

    if rep["citations"]:
        print(f"\n--- SOURCES ---")
        for cit in rep["citations"]:
            print(f"  📄 {cit['fichier']}")
            print(f"     « {cit['extrait'][:100]}... »")

    if rep["confiance"] is not None:
        print(f"\nConfiance : {rep['confiance']:.3f}")
    if rep["llm"]:
        print(f"LLM utilisé : {rep['llm']}")


if __name__ == "__main__":
    print("Assistant RAG Niveau 2 — Tapez votre question (ou 'quit' pour sortir)")
    while True:
        try:
            question = input("\nQuestion > ").strip()
            if question.lower() in ("quit", "exit", "q"):
                break
            if not question:
                continue
            rep = repondre(question)
            afficher_reponse(rep)
        except (KeyboardInterrupt, EOFError):
            break
    print("\nAu revoir!")