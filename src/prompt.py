"""
Construction du prompt LLM pour le Niveau 2.
Transforme les résultats RAG en documents numérotés et génère le message système.
"""

SYSTEM_PROMPT = """Tu es un assistant technique spécialisé dans la documentation d'équipe automobile.

RÈGLES STRICTES :
1. Réponds UNIQUEMENT avec les documents fournis ci-dessous. N'invente JAMAIS d'information.
2. Cite pour chaque information le fichier source et un extrait copié MOT POUR MOT du document.
3. Recopie les valeurs, unités et chiffres EXACTEMENT tels qu'ils apparaissent dans les documents.
4. Si les documents ne suffisent pas pour répondre, utilise le statut "je_ne_sais_pas".
5. N'utilise PAS un document marqué « PÉRIMÉ, remplacé par X ». Utilise le document de remplacement.
6. Si un document est marqué « NOTE INFORMELLE », signale-le dans ta réponse.
7. Réponds en français.

FORMAT DE SORTIE IMPOSÉ (JSON strict) :
{
  "statut": "ok" ou "je_ne_sais_pas",
  "reponse": "ta réponse en français",
  "citations": [
    {"fichier": "nom_du_fichier", "extrait": "extrait copié mot pour mot du document"}
  ]
}

Si tu ne peux pas répondre, mets "statut": "je_ne_sais_pas" et "reponse": "Je ne sais pas sur la base des documents fournis."
"""


def construire_documents(resultats: list) -> str:
    """
    Transforme les résultats RAG en documents numérotés avec étiquettes.

    Args:
        resultats: liste de dicts avec fichier, section, categorie, voiture,
                   revision, fiabilite, obsolete_remplace_par, texte

    Returns:
        Chaîne de caractères avec les documents formatés
    """
    docs = []
    for i, r in enumerate(resultats, 1):
        etiquettes = [f"[Document {i}]"]
        etiquettes.append(f"Fichier : {r['fichier']}")

        if r.get("categorie"):
            etiquettes.append(f"Catégorie : {r['categorie']}")
        if r.get("voiture"):
            etiquettes.append(f"Voiture : {r['voiture']}")
        if r.get("revision"):
            etiquettes.append(f"Révision : {r['revision']}")

        # Marquer les documents périmés
        if r.get("obsolete_remplace_par"):
            etiquettes.append(f"⚠️ PÉRIMÉ, remplacé par {r['obsolete_remplace_par']}")

        # Marquer les notes informelles
        if r.get("fiabilite") == "faible":
            etiquettes.append("⚠️ NOTE INFORMELLE")

        etiquettes.append("")  # ligne vide
        etiquettes.append(r["texte"])
        etiquettes.append("")  # ligne vide
        etiquettes.append("---")
        etiquettes.append("")

        docs.append("\n".join(etiquettes))

    return "\n".join(docs)


def construire_messages(question: str, resultats: list) -> list:
    """
    Construit la liste de messages pour l'API LLM.

    Args:
        question: la question de l'utilisateur
        resultats: les résultats RAG

    Returns:
        liste de messages au format OpenAI
    """
    documents_texte = construire_documents(resultats)

    user_message = f"""DOCUMENTS FOURNIS :

{documents_texte}

QUESTION : {question}

Réponds en JSON strict en suivant le format imposé."""

    return [
        {"role": "system", "content": SYSTEM_PROMPT},
        {"role": "user", "content": user_message},
    ]