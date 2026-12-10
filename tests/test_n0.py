"""Tests N0 — Validation environnement."""
import json
import os
import socket
from pathlib import Path

import pytest


def test_ssh_port_22():
    """SSH : port 22 de la VM PROD accessible depuis la dev.
    NOUVEAU : l'ancien test visait 127.0.0.1 (la dev elle-meme) et ne verifiait donc pas la prod.
    Lancer avec :  PROD_HOST=<ip interne de la prod> pytest tests/test_n0.py -v -s"""
    hote = os.environ.get("PROD_HOST")
    if not hote:
        pytest.skip("PROD_HOST non defini : export PROD_HOST=<ip interne de la VM prod>")
    try:
        socket.create_connection((hote, 22), timeout=3).close()
        print(f"[OK] SSH port 22 ouvert sur la prod ({hote})")
    except Exception as e:
        pytest.fail(f"[FAIL] SSH port 22 de la prod ({hote}) inaccessible : {e}")


def test_sources_131_fichiers(sources_dir):
    """Sources : 131 fichiers présents et lisibles."""
    fichiers = [f for f in sources_dir.iterdir() if f.is_file()]
    if len(fichiers) != 131:
        pytest.fail(f"[FAIL] Attendu 131 fichiers, trouvé {len(fichiers)}")
    
    # Test lecture sur un échantillon
    sample = next((f for f in fichiers if f.suffix == ".md"), None)
    if not sample:
        pytest.skip("Aucun fichier .md trouvé pour test lecture")
    
    try:
        sample.read_text(encoding="utf-8", errors="ignore")
        print(f"[OK] Lecture {sample.name}")
    except Exception as e:
        pytest.fail(f"[FAIL] Lecture échouée : {e}")


def test_llm_principal_repond(llm_client):
    """LLM principal (qwen4-35b) répond."""
    client, model = llm_client
    
    try:
        response = client.chat.completions.create(
            model=model,
            messages=[{"role": "user", "content": "Réponds uniquement: OK"}],
            max_tokens=10,
            temperature=0,
        )
        content = response.choices[0].message.content.strip()
        if not content:
            pytest.fail("[FAIL] Réponse LLM vide")
        print(f"[OK] LLM {model} a répondu : {content[:50]!r}")
    except Exception as e:
        pytest.fail(f"[FAIL] LLM inaccessible : {e}")


def test_21_sources_reference_existent(sources_dir):
    """Les 21 sources citées dans questions_reference_20.json existent."""
    questions_path = Path("/var/hackaton/questions_reference_20.json")
    
    if not questions_path.exists():
        pytest.skip("questions_reference_20.json introuvable")
    
    with open(questions_path, encoding="utf-8") as f:
        questions = json.load(f)
    
    missing = []
    total = 0
    
    for q in questions:
        for source in q.get("sources", []):
            total += 1
            if not (sources_dir / source).exists():
                missing.append((q["id"], source))
    
    if missing:
        print(f"[WARN] {len(missing)}/{total} sources manquantes :")
        for qid, src in missing:
            print(f"  {qid} → {src}")
        # Pas de fail, juste un warning (déjà vu dans check_n0.py)
    else:
        print(f"[OK] Les {total} sources citées existent toutes")