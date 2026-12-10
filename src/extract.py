import base64
import hashlib
import json
import os
import re
from pathlib import Path
from tempfile import NamedTemporaryFile, TemporaryDirectory
from textwrap import wrap

import fitz
from bs4 import BeautifulSoup

from meta import metadonnees
from settings import DATA, SOURCES

CACHE = DATA / "text-cache"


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
        # Conserver les cellules sur la même ligne.
        for tr in soup.find_all("tr"):
            cellules = [c.get_text(" ", strip=True) for c in tr.find_all(["td", "th"])]
            tr.replace_with(" | ".join(cellules) + "\n")
        return soup.get_text("\n\n")
    if ext == ".png":
        from llm import MODEL, create_client

        b64 = base64.b64encode(p.read_bytes()).decode()
        prompt = (
            "Transcris fidèlement TOUT le texte de cette image : titres, valeurs, unités, "
            "légendes, axes. Mets les tableaux en Markdown. Décris brièvement ce que "
            "montre le schéma ou la courbe. N'invente rien."
        )
        content = [
            {"type": "text", "text": prompt},
            {"type": "image_url", "image_url": {"url": f"data:image/png;base64,{b64}"}},
        ]
        with create_client() as client:
            response = client.chat.completions.create(
                model=MODEL, temperature=0, messages=[{"role": "user", "content": content}],
            )
        return re.sub(r"<think>.*?</think>", "", response.choices[0].message.content or "", flags=re.S)
    raise ValueError(f"Unsupported file format: {ext}")

def texte_de(p):
    if p.suffix.lower() != ".png":
        text = lire(p)
        if not text.strip():
            raise ValueError("No text extracted")
        return text
    digest = hashlib.sha256(p.read_bytes()).hexdigest()
    cached = CACHE / f"{digest}{p.suffix.lower()}.txt"
    if cached.exists():
        return cached.read_text(encoding="utf-8")
    text = lire(p)
    if not text.strip():
        raise ValueError("No text extracted")
    with NamedTemporaryFile(mode="w", encoding="utf-8", dir=CACHE, delete=False) as output:
        output.write(text)
    os.replace(output.name, cached)
    return text


TAILLE = int(os.environ.get("TAILLE_CHUNK", 1000))


def decouper(texte, taille=TAILLE):
    """Découpe par section et conserve chaque ligne de tableau."""
    if taille <= 0:
        raise ValueError("TAILLE_CHUNK doit être positif")
    texte = texte.strip()
    if not texte:
        return []
    section = texte.splitlines()[0].strip("#* ")
    chunks = []
    titre_vu = False
    morceaux = []
    contenu = False
    for bloc in re.split(r"\n[ \t]*\n|\n(?=#{1,6}[ \t])", texte):
        bloc = bloc.strip()
        if not bloc:
            continue
        titre = re.match(r"#{1,6}[ \t]+([^\n]+)", bloc)
        if titre:
            if contenu and titre_vu:
                chunks.append((section, "\n".join(morceaux)))
                morceaux = []
                contenu = False
            titre_vu = True
            section = titre.group(1).strip()
            morceaux.append(titre.group(0))
            bloc = bloc[titre.end():].strip()
        if not bloc:
            continue
        for ligne in bloc.splitlines():
            if not contenu and re.match(r"\**(?:r[ée]f\.?|r[ée]vision|date|v[ée]hicules?)\s*:", ligne, re.I):
                morceaux.append(ligne)
                continue
            lignes = [ligne] if "|" in ligne else wrap(ligne, width=taille, replace_whitespace=False)
            for fragment in lignes:
                if contenu and len("\n".join(morceaux)) + 1 + len(fragment) > taille:
                    chunks.append((section, "\n".join(morceaux)))
                    morceaux = []
                morceaux.append(fragment)
                contenu = True
    if morceaux:
        if not contenu and chunks:
            derniere_section, dernier_texte = chunks[-1]
            chunks[-1] = (derniere_section, "\n".join([dernier_texte, *morceaux]))
        else:
            chunks.append((section, "\n".join(morceaux)))
    return chunks


def main():
    CACHE.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=DATA) as temporary:
        extract(Path(temporary) / "chunks.jsonl")


def extract(pending):
    stats = []
    failed = []
    unspecified_vehicles = 0
    missing_revisions = 0
    with pending.open("w", encoding="utf-8") as out:
        for p in sorted(SOURCES.iterdir()):
            if not p.is_file():
                continue
            try:
                texte = texte_de(p)
            except Exception as e:
                print(f"[ERROR] {p.name}: {e}")
                failed.append(p.name)
                continue
            meta = metadonnees(p.name, texte)
            unspecified_vehicles += meta["voiture"] == "non_precise"
            missing_revisions += meta["revision"] is None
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
    print(f"Successful: {len(stats)}. Failed: {len(failed)}.")
    print(f"Vehicle unspecified: {unspecified_vehicles}. Revision absent: {missing_revisions}.")
    if failed or not stats:
        raise SystemExit("Extraction incomplete. The previous index remains active.")
    os.replace(pending, DATA / "pending-chunks.jsonl")


if __name__ == "__main__":
    main()
