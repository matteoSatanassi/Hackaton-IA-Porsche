import json, re, numpy as np
from sentence_transformers import SentenceTransformer
from stockage import charger_stockage

EMB = "sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2"
SEUIL = 0.25

chunks = [json.loads(l) for l in open("data/chunks.jsonl", encoding="utf-8")]
stockage = charger_stockage()
modele = SentenceTransformer(EMB)
TEXTES = [c["texte_index"].lower() for c in chunks]

VOITURES = {"Mistral": ["mistral", "m26"], "Sirocco": ["sirocco", "s25"], "Libeccio": ["libeccio", "l24"]}
VIDES = {"quel", "quelle", "quels", "quelles", "pour", "dans", "avec", "comment", "faire", "sont", "est-ce", "cette"}

def voiture_demandee(q):
    q = q.lower()
    for v, mots in VOITURES.items():
        if any(re.search(rf"\b{m}\b", q) for m in mots):
            return v
    return None

def base_doc(nom):
    return re.sub(r"_rev[a-z0-9]+", "", nom.rsplit(".", 1)[0].lower())

groupes = {}
for c in chunks:
    groupes.setdefault(base_doc(c["fichier"]), set()).add((c["revision"] or "", c["fichier"]))
REMPLACE_PAR = {}
for g in groupes.values():
    if len(g) > 1:
        recent = max(g)[1]
        for _, f in g:
            if f != recent:
                REMPLACE_PAR[f] = recent

def search(q, k=5, categorie=None, voiture=None):
    voiture = voiture or voiture_demandee(q)
    sem = stockage.scores_sens(modele.encode([q], normalize_embeddings=True)[0])
    mots = [m for m in re.findall(r"\w+", q.lower()) if len(m) > 3 and m not in VIDES]
    lex = np.array([sum(m[:6] in t for m in mots) / max(len(mots), 1) for t in TEXTES])
    score = 0.7 * sem + 0.3 * lex          # recherche hybride : sens + mots exacts
    
    # Boost procédure quand la question porte sur une opération
    q_lower = q.lower()
    if any(mot in q_lower for mot in ["couple", "serrage", "roue", "pneu", "couverture", "montage"]):
        for i in range(len(score)):
            if chunks[i]["categorie"] == "procedure":
                score[i] *= 1.15
    
    # Garde-fou : refus si aucun chunk n'a un score suffisant
    score_max = float(np.max(score))
    if score_max < 0.30:
        return {"question": q, "resultats": [], "message": "Aucun résultat pertinent dans la documentation."}
    
    res = []
    for i in np.argsort(-score):
        c = chunks[i]
        if sem[i] < SEUIL:
            continue
        if categorie and c["categorie"] != categorie:
            continue
        if voiture and c["voiture"] not in (voiture, "non_precise", "toutes"):
            continue
        res.append({"fichier": c["fichier"], "section": c["section"], "categorie": c["categorie"],
                    "voiture": c["voiture"], "revision": c["revision"], "fiabilite": c["fiabilite"],
                    "obsolete_remplace_par": REMPLACE_PAR.get(c["fichier"]),
                    "score": round(float(score[i]), 3), "texte": c["texte"]})
        if len(res) == k:
            break
    res.sort(key=lambda r: r["obsolete_remplace_par"] is not None)
    if not res:
        return {"question": q, "resultats": [], "message": "Aucun résultat pertinent dans la documentation."}
    rep = {"question": q, "voiture_detectee": voiture, "resultats": res}
    voitures = {r["voiture"] for r in res if r["voiture"] in VOITURES}
    if not voiture and len(voitures) > 1:
        rep["ambigu"] = f"Question ambiguë : précisez la voiture ({', '.join(sorted(voitures))})."
    return rep