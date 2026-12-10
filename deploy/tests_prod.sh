#!/bin/bash
# NIVEAU 4 - Tests exiges sur la prod : health check, charge, resilience
# Utilisation (sur la prod) :  bash tests_prod.sh
URL="http://127.0.0.1:3000"
Q="Quel liquide de frein pour la Mistral ?"
ok()  { echo "[OK]    $*"; }
ko()  { echo "[ERROR] $*"; }
ask() { curl -s -G "$URL/ask" --data-urlencode "q=$1" --max-time 40; }

echo "== 1. Health check"
curl -s "$URL/health" | grep -q '"rag":true' && ok "/health : assistant + RAG en ligne" || ko "/health"

echo "== 2. Question normale + 'je ne sais pas'"
ask "$Q" | grep -q '"sources":\[{' && ok "reponse sourcee" || ko "reponse sourcee"
ask "Quel est le prix de la Mistral ?" | grep -q "je ne sais pas" && ok "hors corpus -> je ne sais pas" || ko "hors corpus"

echo "== 3. Charge : 3 utilisateurs simultanes"
for i in 1 2 3; do
  curl -s -o /dev/null -G "$URL/ask" --data-urlencode "q=$Q" -w "   utilisateur $i : HTTP %{http_code} en %{time_total} s\n" --max-time 60 &
done
wait

echo "== 4. Resilience : LLM principal coupe -> le secours prend le relais"
grep -q LLM_URL_SECOURS /home/coder/ecr-prod/.env || echo "   (attention : pas de LLM_URL_SECOURS dans .env -> ce sera le mode degrade)"
sudo systemctl set-environment LLM_URL=https://llm-principal-coupe.invalid/v1
sudo mkdir -p /etc/systemd/system/ecr-assistant.service.d
printf "[Service]\nEnvironment=LLM_URL=https://llm-principal-coupe.invalid/v1\n" | sudo tee /etc/systemd/system/ecr-assistant.service.d/panne.conf > /dev/null
sudo systemctl daemon-reload && sudo systemctl restart ecr-assistant && sleep 6
ask "$Q" | grep -o '"mode":"[^"]*"' | sed 's/^/   /'
sudo rm /etc/systemd/system/ecr-assistant.service.d/panne.conf && sudo systemctl unset-environment LLM_URL
sudo systemctl daemon-reload && sudo systemctl restart ecr-assistant && sleep 6 && ok "LLM principal retabli"

echo "== 5. Resilience : RAG arrete -> message clair"
sudo systemctl stop ecr-rag && sleep 2
ask "$Q" | grep -q "erreur RAG" && ok "RAG arrete -> 'recherche documentaire indisponible'" || ko "RAG arrete"
curl -s "$URL/health" | grep -q '"degrade"' && ok "/health signale l'etat degrade" || ko "/health en degrade"
sudo systemctl start ecr-rag && echo "   RAG redemarre (le modele se recharge ~20 s)"

echo "== Logs (5 dernieres questions)"
journalctl -u ecr-assistant --no-pager -n 50 | grep '"question"' | tail -5