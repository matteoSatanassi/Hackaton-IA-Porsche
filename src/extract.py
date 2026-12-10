import json, re, base64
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
            return "\n\n".join(page.get_text() for page in d)
    if ext in (".html", ".htm"):
        soup = BeautifulSoup(p.read_text(encoding="utf-8", errors="ignore"), "html.parser")
        for t in soup(["script", "style"]):
            t.decompose()
        for h in soup.find_all(["h1", "h2", "h3", "h4"]):
            h.string = "## " + h.get_text(" ", strip=True)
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
    c = CACHE / (p.name + ".txt")
    if c.exists():
        return c.read_text(encoding="utf-8")
    t = lire(p)
    c.write_text(t, encoding="utf-8")
    return t

def decouper(texte, taille=1800):
    blocs = []
    for b in re.split(r"\n\s*\n", texte):
        b = b.strip()
        while len(b) > taille:
            blocs.append(b[:taille]); b = b[taille:]
        if b:
            blocs.append(b)
    chunks, cur, section, sec_cur = [], "", "", ""
    for b in blocs:
        m = re.match(r"#{1,4}\s+(.+)", b)
        if m:
            section = m.group(1).strip()
        if cur and len(cur) + len(b) > taille:
            chunks.append((sec_cur, cur.strip())); cur = ""
        if not cur:
            sec_cur = section
        cur += "\n\n" + b
    if cur.strip():
        chunks.append((sec_cur, cur.strip()))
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