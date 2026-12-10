import os
import re

import numpy as np
from sentence_transformers import SentenceTransformer

from index_files import load_index
from meta import VOITURES, voitures_dans
from settings import EMBEDDING_MODEL

SEUIL = 0.25
# NOUVEAU : poids selon la fiabilite du document (remplace le bonus "procedure" sur mots-cles,
# qui etait regle sur les questions de test). S'applique a TOUTES les questions.
POIDS_FIABILITE = {"haute": 1.10, "normale": 1.0, "faible": 0.6, "hors_sujet": 0.5}
POIDS_OBSOLETE = 0.8      # une revision remplacee par une plus recente compte moins
MAX_PAR_FICHIER = 2       # pas plus de 2 morceaux du meme fichier dans les resultats
# Ancien bonus de l'equipe (x1,15 sur les procedures si la question contient certains mots).
# Desactive par defaut car regle sur les questions de test ; BONUS_PROCEDURE=1 pour le reactiver
# et comparer les scores.
BONUS_PROCEDURE = os.environ.get("BONUS_PROCEDURE", "0") == "1"

chunks, V = load_index()
modele = SentenceTransformer(EMBEDDING_MODEL)
if V.shape[1] != modele.get_sentence_embedding_dimension():
    raise ValueError("Index dimensions do not match the embedding model")
TEXTES = [c["texte_index"].lower() for c in chunks]

VIDES = {"quel", "quelle", "quels", "quelles", "pour", "dans", "avec", "comment", "faire", "sont", "est-ce", "cette"}

def voiture_demandee(q):
    q = q.lower()
    for v, mots in VOITURES.items():
        if any(re.search(rf"\b{m}\b", q) for m in mots):
            return v
    return None

def base_doc(nom):
    return re.sub(r"_rev[a-z0-9]+", "", nom.rsplit(".", 1)[0].lower())

def ordre_revision(revision):
    return [(partie.isdigit(), int(partie) if partie.isdigit() else partie)
            for partie in re.findall(r"\d+|\D+", (revision or "").upper())]


groupes = {}
for c in chunks:
    document = (c["revision"], c["fichier"])
    groupes.setdefault(("nom", base_doc(c["fichier"])), set()).add(document)
    reference = (c.get("reference") or "").strip().upper()
    if reference and reference != "BROUILLON":
        groupes.setdefault(("reference", reference), set()).add(document)
REMPLACE_PAR = {}
for groupe in groupes.values():
    revision_recente, fichier_recent = max(groupe, key=lambda doc: (ordre_revision(doc[0]), doc[1]))
    for revision, fichier in groupe:
        if ordre_revision(revision) < ordre_revision(revision_recente):
            REMPLACE_PAR[fichier] = fichier_recent


def search(q, k=5, categorie=None, voiture=None):
    voiture = voiture or voiture_demandee(q)
    sem = V @ modele.encode([q], normalize_embeddings=True)[0]
    mots = [m for m in re.findall(r"\w+", q.lower()) if len(m) > 3 and m not in VIDES]
    lex = np.array([sum(m[:6] in t for m in mots) / max(len(mots), 1) for t in TEXTES])
    score = 0.7 * sem + 0.3 * lex          # recherche hybride : sens + mots exacts

    # NOUVEAU : ponderation par fiabilite (TSB > normal > note informelle) et revision obsolete
    poids = np.array([POIDS_FIABILITE.get(c["fiabilite"], 1.0) *
                      (POIDS_OBSOLETE if c["fichier"] in REMPLACE_PAR else 1.0) for c in chunks])
    score = score * poids
    if BONUS_PROCEDURE and any(m in q.lower() for m in ["couple", "serrage", "roue", "pneu", "couverture", "montage"]):
        score = score * np.array([1.15 if c["categorie"] == "procedure" else 1.0 for c in chunks])

    # Garde-fou : refus si aucun chunk n'a un score suffisant
    score_max = float(np.max(score))
    if score_max < 0.30:
        return {"question": q, "resultats": [], "message": "Aucun résultat pertinent dans la documentation."}

    if k <= 0:
        return {"question": q, "resultats": []}
    res, par_fichier = [], {}
    for i in sorted(range(len(chunks)), key=lambda i: (chunks[i]["fichier"] in REMPLACE_PAR, -score[i])):
        c = chunks[i]
        if sem[i] < SEUIL:
            continue
        if categorie and c["categorie"] != categorie:
            continue
        if not categorie and c["categorie"] == "hors_sujet":      # NOUVEAU : leurres ecartes par defaut
            continue
        # NOUVEAU : c["voiture"] peut valoir "Mistral, Sirocco" (document commun a 2 voitures)
        if voiture and c["voiture"] not in ("non_precise", "toutes") and voiture not in c["voiture"].split(", "):
            continue
        if par_fichier.get(c["fichier"], 0) >= MAX_PAR_FICHIER:    # NOUVEAU : varier les sources
            continue
        par_fichier[c["fichier"]] = par_fichier.get(c["fichier"], 0) + 1
        res.append({"fichier": c["fichier"], "section": c["section"], "categorie": c["categorie"],
                    "voiture": c["voiture"], "revision": c["revision"], "fiabilite": c["fiabilite"],
                    "reference": c.get("reference"), "date": c.get("date"),
                    "obsolete_remplace_par": REMPLACE_PAR.get(c["fichier"]),
                    "score": round(float(score[i]), 3), "texte": c["texte"]})
        if len(res) == k:
            break
    if not res:
        return {"question": q, "resultats": [], "message": "Aucun résultat pertinent dans la documentation."}
    rep = {"question": q, "voiture_detectee": voiture, "resultats": res}
    # NOUVEAU : ambigu si la question ne cite pas de voiture ET (le 1er resultat est propre a une
    # voiture OU les resultats pertinents concernent au moins 2 voitures). Les resultats tres faibles
    # (< 60 % du meilleur score) ne comptent pas, pour eviter les fausses ambiguites.
    pertinents = [r for r in res if r["score"] >= 0.6 * res[0]["score"]]
    specifiques = {r["voiture"] for r in pertinents if r["voiture"] not in ("toutes", "non_precise")}
    if not voiture and specifiques and (res[0]["voiture"] in specifiques or len(specifiques) > 1):
        specifiques = {v for groupe in specifiques for v in voitures_dans(groupe)}
        rep["ambigu"] = f"Question ambiguë : précisez la voiture ({', '.join(sorted(specifiques))})."
    return rep
