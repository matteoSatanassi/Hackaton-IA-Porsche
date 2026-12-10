import re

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


# NOUVEAU : chaque document commence par un en-tete "Réf. : ... | Révision : C | Date : ... | Véhicule : ..."
# On le lit directement : c'est plus fiable que de deviner a partir du nom de fichier.
# La regex accepte les 3 formes du corpus : "**Réf. :** X" (md), "Réf.\n\n : X" (html), "Réf. : X" (pdf).
def entete(contenu, champ):
    m = re.search(champ + r"\.?\s*:\**\s*([^|\n*]+)", contenu[:800], re.I)
    return m.group(1).strip() if m else None


def voitures_dans(texte):
    t = texte.lower()
    return [v for v, mots in VOITURES.items() if any(re.search(rf"\b{m}\b", t) for m in mots)]


def voiture(nom, contenu=""):
    n = nom.lower()
    if "toutes_voitures" in n:
        return "toutes"
    # 1) En-tete du document (le plus fiable)
    vehicule = entete(contenu, "Véhicule") if contenu else None
    if vehicule:
        if "toutes" in vehicule.lower():
            return "toutes"
        trouvees = voitures_dans(vehicule)
        if trouvees:
            return ", ".join(trouvees)          # ex. "Mistral, Sirocco" pour BoP_notes
    # 2) Nom du fichier
    trouvees = [v for v, mots in VOITURES.items() if any(m in n for m in mots)]
    if trouvees:
        return trouvees[0]
    # 3) Le contenu cite les 3 voitures -> "toutes"
    if contenu and len(voitures_dans(contenu)) == 3:
        return "toutes"
    return "non_precise"


def revision(nom, contenu=""):
    rev = entete(contenu, "Révision") if contenu else None      # NOUVEAU : en-tete d'abord
    if rev:
        return rev.upper()
    m = re.search(r"rev([A-Z0-9]+)|fiche_([AB])\b", nom, re.I)
    return (m.group(1) or m.group(2)).upper() if m else None


def fiabilite(nom, cat):
    # NOUVEAU : un bulletin correctif (TSB) corrige un manuel -> fiabilite haute
    if nom.lower().startswith("tsb-"):
        return "haute"
    return {"note_informelle": "faible", "hors_sujet": "hors_sujet"}.get(cat, "normale")


def metadonnees(nom, contenu=""):
    cat = categorie(nom)
    return {"fichier": nom, "categorie": cat, "voiture": voiture(nom, contenu),
            "revision": revision(nom, contenu), "fiabilite": fiabilite(nom, cat),
            "reference": entete(contenu, "Réf") if contenu else None,      # NOUVEAU
            "date": entete(contenu, "Date") if contenu else None}          # NOUVEAU


if __name__ == "__main__":
    from pathlib import Path
    from collections import Counter
    SRC = next(p for p in [Path("/var/hackaton/sources"), Path("/var/hackathon/sources")] if p.exists())
    CACHE = Path("data/textes")
    lignes = []
    for p in sorted(SRC.iterdir()):
        if p.is_file():
            c = CACHE / (p.name + ".txt")
            lignes.append(metadonnees(p.name, c.read_text(encoding="utf-8") if c.exists() else ""))
    for m in lignes:
        print(f"{m['categorie']:16} {m['voiture']:18} {str(m['revision']):5} {str(m['date']):11} {m['fichier']}")
    print("\n", Counter(m["categorie"] for m in lignes))
    print(" voitures :", Counter(m["voiture"] for m in lignes))
