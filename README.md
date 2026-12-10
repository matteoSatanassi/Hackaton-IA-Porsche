# Hackathon IA & Automobile — RAG ECR

## Préparer l'environnement sur VM1

Depuis la racine du dépôt, avec Python 3 disponible :

```bash
python -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m pip check
```

Le corpus et les questions de référence proviennent de l'organisation. Par
défaut, la recherche du corpus se fait dans `/var/hackaton/sources`, avec
`/var/hackathon/sources` comme autre emplacement. Le fichier
`questions_reference_20.json` est attendu à côté du répertoire des sources.
Les variables `HACKATHON_SOURCES_DIR` et `HACKATHON_QUESTIONS_FILE` permettent
de choisir ces chemins.

Pour le test LLM N0 et la transcription des PNG sans cache, renseigner
`LLM_API_KEY` dans le fichier local `.env`. Les variables facultatives
`LLM_BASE_URL` et `LLM_MODEL` permettent de changer de service. Si le service
nécessite une autorité de certification spécifique, fournir son certificat
PEM avec `LLM_CA_FILE`.

## N0 — Valider l'environnement et cartographier le corpus

```bash
python -m pytest tests/test_n0.py -v -s
python src/meta.py
```

Les tests vérifient le port SSH local, les 131 fichiers sources, la lecture
d'un fichier Markdown et la réponse du LLM principal. Le contrôle des
références peut afficher un avertissement ou être ignoré si le fichier de
questions manque. L'inventaire affiche les catégories et des métadonnées
déduites des noms de fichiers.

## N1 — Lancer l'API avec l'index fourni

Le dépôt contient les passages, les vecteurs et leurs empreintes. Le modèle
multilingue MiniLM doit être en cache ou accessible au premier démarrage.

```bash
python -m uvicorn api:app --app-dir src --host 127.0.0.1 --port 8000
```

Depuis un autre terminal sur la même VM :

```bash
curl -fsS http://127.0.0.1:8000/health
curl -fsS -G http://127.0.0.1:8000/search \
  --data-urlencode 'q=Quel document décrit le remplacement des plaquettes de la Mistral ?' \
  --data-urlencode 'voiture=Mistral'
python -m pytest tests/test_n1.py -v -s
```

Utiliser le port 8001 dans les commandes si le port 8000 est déjà occupé.
Le résultat historique du dépôt est de 17/20 (85 %) au Recall@5. La suite
affiche aussi le rang de la première source attendue pour chaque question.

## N1 — Reconstruire l'index depuis le corpus

```bash
python src/extract.py && python src/index.py
```

L'extraction met en cache les textes par empreinte du fichier source.
Les transcriptions PNG seront recalculées lors de la première construction
avec ce cache. Si l'extraction échoue, elle affiche les fichiers concernés
et termine avec un code d'erreur. L'indexation publie les nouveaux passages
et vecteurs ensemble quand la génération est terminée. Redémarrer l'API
pour charger l'index publié et relancer les tests N1. Les artefacts générés
restent locaux. Pour une reconstruction isolée, définir `RAG_DATA_DIR`
avec un répertoire dédié et conserver cette variable pour l'API et les tests.
