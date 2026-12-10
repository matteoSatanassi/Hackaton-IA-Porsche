import base64
import hashlib
import json
import os
import re
from pathlib import Path
from tempfile import NamedTemporaryFile, TemporaryDirectory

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
            return "\n\n".join(page.get_text() for page in d)
    if ext in (".html", ".htm"):
        soup = BeautifulSoup(p.read_text(encoding="utf-8", errors="ignore"), "html.parser")
        for t in soup(["script", "style"]):
            t.decompose()
        for h in soup.find_all(["h1", "h2", "h3", "h4"]):
            h.string = "## " + h.get_text(" ", strip=True)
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


def decouper(texte, taille=1800):
    blocs = []
    for b in re.split(r"\n\s*\n", texte):
        b = b.strip()
        while len(b) > taille:
            blocs.append(b[:taille])
            b = b[taille:]
        if b:
            blocs.append(b)
    chunks, cur, section, sec_cur = [], "", "", ""
    for b in blocs:
        m = re.match(r"#{1,4}\s+(.+)", b)
        if m:
            section = m.group(1).strip()
        if cur and len(cur) + len(b) > taille:
            chunks.append((sec_cur, cur.strip()))
            cur = ""
        if not cur:
            sec_cur = section
        cur += "\n\n" + b
    if cur.strip():
        chunks.append((sec_cur, cur.strip()))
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
