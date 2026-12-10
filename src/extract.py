import json, os, re, base64
from pathlib import Path
import fitz
from bs4 import BeautifulSoup
from llm import client, MODEL
from meta import metadonnees

SRC = next(p for p in [Path("/var/hackaton/sources"), Path("/var/hackathon/sources")] if p.exists())
CACHE = Path("data/textes")

def lire(p):
    ext = p.suffix.lower()
    if ext == ".md":
        return p.read_text(encoding="utf-8", errors="ignore")
    if ext == ".pdf":
        with fitz.open(p) as d:
            pages = []
            for page in d:
                texte = page.get_text()
                # NOUVEAU : PyMuPDF eclate les tableaux (une cellule par ligne). On les reconstruit
                # ligne par ligne "a | b | c" pour garder le lien entre une valeur et sa ligne.
                try:
                    for tab in page.find_tables().tables:
                        lignes = [" | ".join((c or "").replace("\n", " ") for c in row) for row in tab.extract()]
                        texte += "\n\nTableau :\n" + "\n".join(lignes)
                except Exception:
                    pass
                pages.append(texte)
            return "\n\n".join(pages)
    if ext in (".html", ".htm"):
        soup = BeautifulSoup(p.read_text(encoding="utf-8", errors="ignore"), "html.parser")
        for t in soup(["script", "style"]):
            t.decompose()
        for h in soup.find_all(["h1", "h2", "h3", "h4"]):
            h.string = "## " + h.get_text(" ", strip=True)
        # NOUVEAU : une ligne de tableau -> "a | b | c" (sinon chaque cellule finit sur sa propre ligne)
        for tr in soup.find_all("tr"):
            cellules = [c.get_text(" ", strip=True) for c in tr.find_all(["td", "th"])]
            tr.replace_with(" | ".join(cellules) + "\n")
        return soup.get_text("\n\n")
    if ext == ".png":
        b64 = base64.b64encode(p.read_bytes()).decode()
        r = client.chat.completions.create(model=MODEL, temperature=0, messages=[{"role": "user", "content": [
            {"type": "text", "text": "Transcris fidèlement TOUT le texte de cette image : titres, valeurs, unités, "
             "légendes, axes. Mets les tableaux en Markdown. Décris brièvement ce que montre le schéma ou la courbe. N'invente rien."},
            {"type": "image_url", "image_url": {"url": f"data:image/png;base64,{b64}"}}]}])
        return re.sub(r"<think>.*?</think>", "", r.choices[0].message.content, flags=re.S)
    return ""

def texte_de(p):
    # NOUVEAU : seul le PNG est mis en cache (il coute un appel au LLM). Les autres formats sont
    # relus a chaque fois (rapide) : une amelioration de lire() s'applique donc immediatement.
    c = CACHE / (p.name + ".txt")
    if p.suffix.lower() == ".png" and c.exists():
        return c.read_text(encoding="utf-8")
    t = lire(p)
    c.write_text(t, encoding="utf-8")
    return t

# Taille max d'un chunk : reglable sans toucher au code (TAILLE_CHUNK=1800 python3 src/extract.py)
TAILLE = int(os.environ.get("TAILLE_CHUNK", 1000))


def decouper(texte, taille=TAILLE):
    """NOUVEAU : decoupage par SECTION (titre markdown) puis par paragraphes, max ~1000 caracteres.
    Une section = une unite de sens (une procedure, un tableau) : on ne la melange pas avec la
    suivante. La section par defaut est la 1re ligne du document (son titre), utile pour les PDF."""
    lignes = [l for l in texte.splitlines() if l.strip()]
    titre_doc = lignes[0].strip("#* ").strip() if lignes else ""
    sections, section, courant = [], titre_doc, []
    for b in re.split(r"\n\s*\n", texte):
        b = b.strip()
        if not b:
            continue
        m = re.match(r"#{1,4}\s+(.+)", b)
        if m:                                           # nouveau titre -> nouvelle section
            if courant:
                sections.append((section, courant))
            section, courant = m.group(1).strip(), []
        courant.append(b)
    if courant:
        sections.append((section, courant))

    chunks, report = [], ""
    for section, blocs in sections:
        cur, report = report, ""          # un petit reste de la section precedente est rattache ici
        for b in blocs:
            while len(b) > taille:                      # paragraphe geant : on le coupe
                chunks.append((section, (cur + "\n\n" + b[:taille]).strip())); cur = ""; b = b[taille:]
            # on ne coupe pas si le morceau en cours est encore petit (ex. titre + en-tete seuls) :
            # il reste attache au contenu qui suit, sinon on obtient un chunk "en-tete" sans contenu
            if cur and len(cur) + len(b) > taille and len(cur) > 300:
                chunks.append((section, cur.strip())); cur = ""
            cur += "\n\n" + b
        if len(cur.strip()) < 300 and section is not sections[-1][0]:
            report = cur                                # trop petit : rattache a la section suivante
        elif len(cur.strip()) > 40:                     # on ignore un titre seul
            chunks.append((section, cur.strip()))
    if len(report.strip()) > 40:
        chunks.append((sections[-1][0], report.strip()))
    return chunks

stats = []
with open("data/chunks.jsonl", "w", encoding="utf-8") as out:
    for p in sorted(SRC.iterdir()):
        if not p.is_file():
            continue
        try:
            texte = texte_de(p)
        except Exception as e:
            print(f"[ERROR] {p.name}: {e}")
            continue
        meta = metadonnees(p.name, texte)
        morceaux = decouper(texte)
        stats.append((len(texte.split()), p.name, len(morceaux)))
        print(f"[OK] {p.name:45} {len(texte.split()):6} mots  {len(morceaux):3} chunks")
        for i, (section, c) in enumerate(morceaux):
            out.write(json.dumps({**meta, "id": f"{p.name}#{i}", "section": section,
                "texte": c,
                "texte_index": f"[{p.name} | {meta['categorie']} | {meta['voiture']} | {section}]\n{c}"},
                ensure_ascii=False) + "\n")

print(f"\nTotal : {sum(s[2] for s in stats)} chunks pour {len(stats)} fichiers")
print("10 documents les plus longs (en mots) :")
for mots, nom, n in sorted(stats, reverse=True)[:10]:
    print(f"  {mots:6} mots  {nom}")