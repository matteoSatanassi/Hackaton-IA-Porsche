# Déploiement N4 sur VM2

Les services ciblent le compte `coder` et le dépôt
`/home/coder/Hackaton-IA-Porsche`. Copier la révision à déployer, y compris
`data/chunks.jsonl` et `data/vectors.npy` issus de la même indexation.
L'encodeur doit être disponible dans le cache Hugging Face de `coder` ou
téléchargeable au premier démarrage.

```bash
cd /home/coder/Hackaton-IA-Porsche
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python -c 'from pathlib import Path; import numpy as np; rows = len(Path("data/chunks.jsonl").read_text(encoding="utf-8").splitlines()); vectors = np.load("data/vectors.npy", mmap_mode="r"); assert vectors.shape == (rows, 384), vectors.shape'
```

Configurer les deux endpoints et leurs clés dans `/etc/ecr/assistant.env` à
partir du fichier d'exemple. Le fichier doit être lisible par root uniquement.
Les variables peuvent aussi définir `LLM_TIMEOUT` pour ajuster le budget par
appel LLM. La valeur initiale de 4 s laisse du temps pour le fallback dans
l'objectif de 10 s, à mesurer sur VM2.

Vérifier quels services écoutent les ports 80, 443, 3000 et 8000 avec
`sudo ss -ltnp`. Si le site Nginx préinstallé utilise le port 3000, déplacer
cette écoute dans la configuration existante avant de démarrer l'assistant.
Préserver le site code-server sur son propre port.

```bash
sudo install -m 644 deploy/n4/ecr-{rag,assistant}.service /etc/systemd/system/
sudo systemctl daemon-reload
sudo systemctl enable --now ecr-rag ecr-assistant
curl -fsS http://127.0.0.1:8000/health
curl -fsS http://127.0.0.1:3000/health
```

Remplacer `VM2_HOSTNAME` dans le site Nginx par le nom public et ajuster
les chemins vers le certificat et sa clé, en fonction du certificat
provisionné sur VM2. Installer le site, exécuter `sudo nginx -t`, puis
recharger Nginx. L'assistant répond à `/health` et `/ask`, le RAG à
`/rag/health` et `/rag/search`.

Suivre [la recette N4](../../docs/test_n4.md). Pour consulter les requêtes et
leurs résultats, utiliser `sudo journalctl -u ecr-assistant -u ecr-rag -o cat`.
Un basculement réussi apparaît avec `"llm": "secours"`. Une panne RAG vue
par l'assistant apparaît avec `"answer_status": "erreur"`.
