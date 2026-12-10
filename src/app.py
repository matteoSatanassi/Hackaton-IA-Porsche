"""
API de l'assistant (N2) + page web du chatbot (N3), sur le même serveur.
Lancement depuis la racine du dépôt : python -m uvicorn app:app --app-dir src --host 0.0.0.0 --port 3000
Puis ouvrir http://localhost:3000

Deux formats d'appel :
  - POST /ask {"question": ...}           -> format N2 complet (terminal, tests, scripts)
  - GET  /ask?q=...&voiture=...&...        -> format attendu par l'interface static/index.html
"""
import json
import re
from pathlib import Path

import httpx
from fastapi import FastAPI
from fastapi.responses import FileResponse
from pydantic import BaseModel

from assistant import RAG_URL, repondre

app = FastAPI(title="Assistant RAG ECR")
PAGE = Path(__file__).resolve().parents[1] / "static" / "index.html"

# Niveaux de confiance, choisis d'après la calibration (scores des 20 questions de référence :
# min 0.477, médiane 0.626, max 0.771). Ajustables ici.
CONFIANCE_HAUTE = 0.60
CONFIANCE_MOYENNE = 0.45


# Une question courte n'est complétée par la précédente que si elle ressemble à une suite
# (« et pour la Sirocco ? », « même chose pour la S25 »). « salut » ou « merci » ne le sont pas.
DEBUTS_SUITE = ("et ", "et,", "pour la", "pour le", "pour les", "même chose", "meme chose", "pareil", "aussi")
NOMS_VOITURES = ("mistral", "sirocco", "libeccio", "m26", "s25", "l24")


def sans_voiture(texte):
    """Retire les noms de voiture d'une question (« ... de la Mistral M26 ? » -> « ... ? »)."""
    t = re.sub(r"\b(de |pour )?(la |le )?(" + "|".join(NOMS_VOITURES) + r")\b", " ", texte, flags=re.I)
    return re.sub(r"\s+", " ", t).strip()


def est_une_suite(q):
    t = q.lower().strip()
    return t.startswith(DEBUTS_SUITE) or any(v in t for v in NOMS_VOITURES)


# Messages de politesse : réponse fixe, sans recherche ni LLM (aucune information technique donnée).
# Seul un message ENTIÈREMENT social est concerné : « bonjour, quel liquide de frein ? » part au RAG.
PRESENTATION = ("Bonjour ! Je suis l'assistant technique de l'écurie ECR. Posez-moi une question sur la "
                "documentation : procédures, réglages, sécurité, télémétrie, codes défaut... Vous pouvez "
                "filtrer par voiture (Mistral, Sirocco, Libeccio) et par catégorie. Chaque réponse cite ses sources.")
MESSAGES_SOCIAUX = {
    PRESENTATION: ("salut", "bonjour", "bonsoir", "hello", "coucou", "hey", "yo", "aide", "help",
                   "qui es tu", "tu es qui", "tu fais quoi", "que sais tu faire", "comment ca marche"),
    "Avec plaisir ! Une autre question technique ?": ("merci", "merci beaucoup", "merci bien", "super merci", "top merci"),
    "Très bien. Une autre question ?": ("ok", "okay", "d accord", "dac", "parfait", "super", "top", "ca marche"),
    "Je vais bien, merci ! Quelle est votre question technique ?": ("ca va", "comment ca va", "ca va bien"),
    "Bonne séance, à bientôt !": ("au revoir", "bye", "a plus", "a bientot", "bonne journee", "bonne soiree"),
}


def normaliser(q):
    t = q.lower().strip()
    for a, b in (("ç", "c"), ("à", "a"), ("â", "a"), ("é", "e"), ("è", "e"), ("ê", "e"), ("ô", "o"), ("'", " "), ("-", " ")):
        t = t.replace(a, b)
    return re.sub(r"[^a-z ]", "", re.sub(r"\s+", " ", t)).strip()


def reponse_sociale(q):
    """Renvoie la réponse fixe si le message est uniquement une formule de politesse, sinon None."""
    t = normaliser(q)
    for reponse, formules in MESSAGES_SOCIAUX.items():
        if t in formules:
            return reponse
    return None


class QuestionRequest(BaseModel):
    question: str
    voiture: str | None = None
    categorie: str | None = None


@app.get("/")
def page():
    """Sert l'interface web (N3)."""
    return FileResponse(PAGE)


@app.get("/health")
def health():
    """État de l'assistant ET du service RAG (exigé au N4 : l'application signale l'indisponibilité du RAG)."""
    try:
        rag = httpx.get(f"{RAG_URL}/health", timeout=3).json().get("status", "?")
    except Exception:
        rag = "indisponible"
    return {"status": "ok", "rag": rag}


@app.post("/ask")
def ask(req: QuestionRequest):
    """Format N2 complet."""
    sociale = reponse_sociale(req.question)
    if sociale:
        return {"statut": "conversation", "reponse": sociale, "citations": [], "passages": [],
                "confiance": None, "llm": None}
    return repondre(req.question, req.voiture, req.categorie)


def niveau_confiance(rep):
    """Score numérique du RAG -> libellé attendu par l'interface."""
    if rep["statut"] == "je_ne_sais_pas":
        return "aucune"
    if rep["statut"] != "ok":
        return "faible"
    score = rep.get("confiance") or 0
    if score >= CONFIANCE_HAUTE:
        return "haute"
    if score >= CONFIANCE_MOYENNE:
        return "moyenne"
    return "faible"


def format_interface(rep):
    """Traduit la réponse de repondre() dans le format lu par static/index.html."""
    statut = rep["statut"]
    resultats = [p for p in rep.get("passages", []) if isinstance(p, dict)]
    par_fichier = {p["fichier"]: p for p in resultats}

    def source(n, fichier):
        p = par_fichier.get(fichier, {})
        return {"n": n, "fichier": fichier, "section": p.get("section", ""),
                "voiture": p.get("voiture", ""), "revision": p.get("revision") or "—"}

    # Sources = les documents réellement cités (une seule fois chacun)
    sources = []
    for c in rep.get("citations", []):
        f = c.get("fichier")
        if f and f not in [s["fichier"] for s in sources]:
            sources.append(source(len(sources) + 1, f))

    # Mode dégradé : on montre les passages bruts et leurs documents
    passages = []
    if statut == "degrade":
        passages = [f"{p['fichier']} : {p.get('texte', '')[:400]}" for p in resultats[:3]]
        sources = [source(i + 1, p["fichier"]) for i, p in enumerate(resultats[:3])]

    llm = rep.get("llm") or ""
    modes = {
        "ok": "secours" if "secours" in llm.lower() else "principal",
        "je_ne_sais_pas": "je ne sais pas",
        "ambigu": "précision nécessaire",
        "degrade": "dégradé (LLM principal et secours indisponibles)",
        "erreur": "erreur (recherche documentaire indisponible)",
    }
    return {"reponse": rep.get("reponse") or "", "confiance": niveau_confiance(rep),
            "mode": modes.get(statut, statut), "statut": statut, "sources": sources,
            "passages": passages, "llm": llm, "score": rep.get("confiance")}


@app.get("/ask")
def ask_interface(q: str, voiture: str = "", categorie: str = "", historique: str = "[]"):
    """Format attendu par l'interface. Une question de suivi courte (« et pour la Sirocco ? »)
    est complétée par la question précédente."""
    sociale = reponse_sociale(q)
    if sociale:
        # Pas de recherche : on répond poliment. "haute" + mode "conversation" : l'interface n'affiche
        # ni alerte « réponse peu sûre » ni « non trouvé ».
        return {"reponse": sociale, "confiance": "haute", "mode": "conversation", "statut": "conversation",
                "sources": [], "passages": [], "llm": "", "score": None}
    question = q
    try:
        precedents = json.loads(historique)
    except ValueError:
        precedents = []
    # On ignore les messages de politesse de l'historique (« salut », « merci ») pour trouver la vraie question
    precedents = [p for p in precedents if not reponse_sociale(p.get("question", ""))]
    if precedents and len(q.split()) < 6 and est_une_suite(q):
        precedente = precedents[-1].get("question", "")
        # Si la suite change de voiture, on retire l'ancienne voiture de la question précédente
        if any(v in q.lower() for v in NOMS_VOITURES):
            precedente = sans_voiture(precedente)
        question = f"{precedente} {q}".strip()
    return format_interface(repondre(question, voiture or None, categorie or None))
