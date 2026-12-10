#!/bin/bash
# NIVEAU 4 - Deploiement sur la VM prod (a lancer SUR la prod, depuis son terminal)
# Utilisation :  bash deploy_prod.sh
# Pre-requis  :  un fichier /home/coder/.env contenant :
#                  LLM_API_KEY=sk-...
#                  LLM_URL_SECOURS=https://...   (2e endpoint, si fourni)
set -e
DEPOT="https://github.com/matteoSatanassi/Hackaton-IA-Porsche"
BRANCHE="${BRANCHE:-main}"                 # branche a deployer (ex: BRANCHE=front/chatbot bash deploy_prod.sh)
DOSSIER="/home/coder/ecr-prod"
ICI="$(cd "$(dirname "$0")" && pwd)"

echo "== 1. Code source ($BRANCHE)"
if [ -d "$DOSSIER/.git" ]; then
  git -C "$DOSSIER" fetch origin && git -C "$DOSSIER" checkout "$BRANCHE" && git -C "$DOSSIER" pull origin "$BRANCHE"
else
  git clone -b "$BRANCHE" "$DEPOT" "$DOSSIER"
fi
cd "$DOSSIER"
[ -f static/index.html ] || { echo "ERREUR : static/index.html absent de la branche $BRANCHE"; exit 1; }
[ -f src/assistant.py ]  || { echo "ERREUR : src/assistant.py absent de la branche $BRANCHE"; exit 1; }

echo "== 2. Secrets (.env, jamais dans git)"
[ -f /home/coder/.env ] || { echo "ERREUR : creer /home/coder/.env avec LLM_API_KEY=..."; exit 1; }
cp /home/coder/.env "$DOSSIER/.env" && chmod 600 "$DOSSIER/.env"

echo "== 3. Environnement Python"
[ -d .venv ] || python3 -m venv .venv
.venv/bin/pip install -q --upgrade pip
.venv/bin/pip install -q torch --index-url https://download.pytorch.org/whl/cpu   # version CPU, plus legere
.venv/bin/pip install -q -r "$ICI/requirements.txt"

echo "== 4. Index : on reutilise data/ (chunks.jsonl + vectors.npy, versionnes dans git)"
[ -f data/chunks.jsonl ] && [ -f data/vectors.npy ] || { echo "Index absent -> reconstruction"; .venv/bin/python src/extract.py && .venv/bin/python src/index.py; }

echo "== 5. Services systemd (redemarrage automatique + logs)"
sudo tee /etc/systemd/system/ecr-rag.service > /dev/null <<UNIT
[Unit]
Description=ECR - API de recherche RAG (port 8000)
After=network.target
[Service]
User=coder
WorkingDirectory=$DOSSIER
EnvironmentFile=$DOSSIER/.env
ExecStart=$DOSSIER/.venv/bin/uvicorn api:app --app-dir src --host 127.0.0.1 --port 8000
Restart=always
RestartSec=3
[Install]
WantedBy=multi-user.target
UNIT
sudo tee /etc/systemd/system/ecr-assistant.service > /dev/null <<UNIT
[Unit]
Description=ECR - Assistant + page web (port 3001)
After=network.target ecr-rag.service
[Service]
User=coder
WorkingDirectory=$DOSSIER
EnvironmentFile=$DOSSIER/.env
Environment=RAG_URL=http://127.0.0.1:8000
ExecStart=$DOSSIER/.venv/bin/uvicorn src.assistant:app --host 127.0.0.1 --port 3001 --workers 2
Restart=always
RestartSec=3
[Install]
WantedBy=multi-user.target
UNIT
sudo systemctl daemon-reload
sudo systemctl enable --now ecr-rag ecr-assistant
sudo systemctl restart ecr-rag ecr-assistant

echo "== 6. Nginx (reverse proxy : ports 3000 et 443 -> assistant 3001)"
sudo mkdir -p /etc/nginx/ssl
[ -f /etc/nginx/ssl/ecr.crt ] || sudo openssl req -x509 -nodes -days 30 -newkey rsa:2048 \
  -keyout /etc/nginx/ssl/ecr.key -out /etc/nginx/ssl/ecr.crt -subj "/CN=ecr-assistant" 2>/dev/null
sudo cp "$ICI/ecr.nginx.conf" /etc/nginx/sites-available/ecr
sudo ln -sf /etc/nginx/sites-available/ecr /etc/nginx/sites-enabled/ecr
# l'ancien site qui occupait le port 3000 est desactive (on garde le fichier)
for f in /etc/nginx/sites-enabled/*; do
  [ "$(basename "$f")" != "ecr" ] && grep -q "listen.*3000" "$f" && sudo rm "$f" && echo "   site desactive : $f"
done
sudo nginx -t && sudo systemctl reload nginx

echo "== 7. Verification"
sleep 25   # le modele d'embeddings se charge au demarrage du RAG
curl -s http://127.0.0.1:8000/health && echo "  <- RAG"
curl -s http://127.0.0.1:3001/health && echo "  <- assistant"
curl -s http://127.0.0.1:3000/health && echo "  <- via nginx"
echo "Deploiement termine. Logs : journalctl -u ecr-assistant -f   |   journalctl -u ecr-rag -f"