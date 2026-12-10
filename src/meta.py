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

def voiture(nom, contenu=""):
    n = nom.lower()
    trouvees = [v for v, mots in VOITURES.items() if any(m in n for m in mots)]
    if "toutes_voitures" in n:
        return "toutes"
    # Si le contenu mentionne les 3 voitures → "toutes"
    if contenu:
        c = contenu.lower()
        if all(any(m in c for m in mots) for mots in VOITURES.values()):
            return "toutes"
    return trouvees[0] if trouvees else "non_precise"

def revision(nom):
    m = re.search(r"rev([A-Z0-9]+)|fiche_([AB])\b", nom, re.I)
    return (m.group(1) or m.group(2)).upper() if m else None

def fiabilite(cat):
    return {"note_informelle": "faible", "hors_sujet": "hors_sujet"}.get(cat, "normale")

def metadonnees(nom, contenu=""):
    cat = categorie(nom)
    return {"fichier": nom, "categorie": cat, "voiture": voiture(nom, contenu),
            "revision": revision(nom), "fiabilite": fiabilite(cat)}

if __name__ == "__main__":
    from pathlib import Path
    from collections import Counter
    SRC = next(p for p in [Path("/var/hackaton/sources"), Path("/var/hackathon/sources")] if p.exists())
    lignes = [metadonnees(p.name) for p in sorted(SRC.iterdir()) if p.is_file()]
    for m in lignes:
        print(f"{m['categorie']:16} {m['voiture']:12} {str(m['revision']):5} {m['fichier']}")
    print("\n", Counter(m["categorie"] for m in lignes))
