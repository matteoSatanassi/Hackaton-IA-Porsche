import re
from collections import Counter

from settings import SOURCES

VOITURES = {"Mistral": ["mistral", "m26"], "Sirocco": ["sirocco", "s25"], "Libeccio": ["libeccio", "l24"]}

CATEGORIES = [  # l'ordre compte : la première règle qui matche gagne
    ("hors_sujet",    ["catering", "hotel", "note_frais", "calendrier", "organigramme", "inventaire", "transport_camion"]),
    ("note_informelle", ["brouillon", "notes_stand_chat", "bop_notes", "compte_rendu"]),
    ("rapport",       ["rapport", "incident_", "debrief"]),
    ("securite",      ["securite", "evacuation", "epi_", "extincteur", "feu_moteur", "brulure", "harnais",
                       "urgence", "fds", "fuel_safety", "coupe_circuit", "drapeaux", "cellule_survie"]),
    ("telemetrie",    ["telemetr", "telemetry", "canaux", "seuils_alarme", "capteurs", "can_bus", "wheel_speed", "courbe", "profile", "temperatures_"]),
    ("reglement",     ["reglement"]),
    ("diagnostic",    ["codes_defaut", "diagnostic", "analyse_huile"]),
    ("reglage",       ["reglage", "setup", "geometrie", "brake_bias", "aero", "antiroulis", "differentiel",
                       "pressions", "corner_weights", "calibration", "shift_cut", "splitter", "consommation"]),
    ("procedure",     ["procedure", "purge", "vidange", "checklist", "changement", "remplacement", "montage",
                       "levage", "inspection", "controle", "pit_stop", "demarrage", "mise_a_jour", "tuft", "fiche_atelier", "couvertures", "stockage"]),
    ("specification", ["spec", "fiche_technique", "datasheet", "manual", "guide", "man-", "tsb-", "catalogue",
                       "couples_serrage", "huiles", "carburant", "liquide", "presentation", "glossaire", "freins_", "batterie", "bougies", "embrayage", "schema", "diagramme", "refroidissement", "note_service"]),
]


def categorie(nom):
    n = nom.lower()
    for cat, mots in CATEGORIES:
        if any(m in n for m in mots):
            return cat
    return "autre"


def voitures_dans(texte):
    t = texte.lower()
    return [v for v, mots in VOITURES.items() if any(re.search(rf"\b{m}\b", t) for m in mots)]


def voiture(nom, contenu=""):
    n = nom.lower()
    vehicule = champ_document(contenu, "v[ée]hicules?")
    if vehicule:
        trouvees = voitures_dans(vehicule)
        if len(trouvees) == len(VOITURES) or re.search(r"\b(tous|toutes)\b", vehicule, re.I):
            return "toutes"
        if trouvees:
            return ", ".join(trouvees)
    if "toutes_voitures" in n:
        return "toutes"
    trouvees = voitures_dans(n.replace("_", " "))
    return ", ".join(trouvees) if trouvees else "non_precise"


def champ_document(contenu, libelle):
    match = re.search(
        rf"(?:^|\|)\s*\**{libelle}\s*:\s*\**([^|\r\n]+)",
        "\n".join(contenu.splitlines()[:30]),
        re.I | re.M,
    )
    return match.group(1).strip().strip("*").strip() if match else None


def revision(nom, contenu=""):
    champ = champ_document(contenu, "r[ée]vision")
    if champ and re.fullmatch(r"[a-z0-9]+", champ, re.I):
        return champ.upper()
    m = re.search(r"rev([A-Z0-9]+)|fiche_([AB])\b", nom, re.I)
    return (m.group(1) or m.group(2)).upper() if m else None


def fiabilite(nom, cat):
    # NOUVEAU : un bulletin correctif (TSB) corrige un manuel -> fiabilite haute
    if nom.lower().startswith("tsb-"):
        return "haute"
    return {"note_informelle": "faible", "hors_sujet": "hors_sujet"}.get(cat, "normale")


def metadonnees(nom, contenu=""):
    cat = categorie(nom)
    return {
        "fichier": nom, "categorie": cat, "voiture": voiture(nom, contenu),
        "revision": revision(nom, contenu), "fiabilite": fiabilite(nom, cat),
        "reference": champ_document(contenu, r"r[ée]f\.?"),
        "date": champ_document(contenu, "date"),
    }


if __name__ == "__main__":
    lignes = [metadonnees(p.name) for p in sorted(SOURCES.iterdir()) if p.is_file()]
    for m in lignes:
        print(f"{m['categorie']:16} {m['voiture']:18} {str(m['revision']):5} {m['fichier']}")
    print("\n", Counter(m["categorie"] for m in lignes))
    print(" voitures :", Counter(m["voiture"] for m in lignes))
