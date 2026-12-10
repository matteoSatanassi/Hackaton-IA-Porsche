# Recette N4 sur VM2

Exécuter depuis la racine du dépôt avec Python 3. Utiliser les URL HTTPS exposées
par Nginx et une question du corpus dont la réponse sourcée a été validée.
Remplacer les trois valeurs d'exemple par celles du déploiement.

```bash
app_url=https://vm2.example
rag_url=https://vm2.example/rag
question='Question validée sur le corpus'

python scripts/n4_acceptance.py normal --app-url "$app_url" --rag-url "$rag_url" --question "$question"
python scripts/n4_acceptance.py primary-down --app-url "$app_url" --rag-url "$rag_url" --question "$question"
python scripts/n4_acceptance.py rag-down --app-url "$app_url" --rag-url "$rag_url" --question "$question"
```

1. Lancer `normal` avec tous les services actifs. Les deux health checks et la
   recherche doivent réussir. Trois requêtes simultanées doivent chacune recevoir
   une réponse sourcée du modèle principal. Le seuil par défaut est de 10 s,
   d'après la cible N3. Le paramètre `--max-latency` permet d'ajuster ce seuil.
2. Rendre uniquement le LLM principal indisponible sur VM2, par exemple en
   remplaçant temporairement son URL côté application et en redémarrant l'application.
   Lancer `primary-down`. Vérifier dans les logs l'échec du principal et la réponse
   du secours. Rétablir la configuration et relancer `normal`.
3. Arrêter uniquement le service RAG, puis lancer `rag-down`. L'application doit
   signaler l'indisponibilité. Redémarrer le RAG et relancer `normal`.
4. Depuis la page web N3 intégrée, vérifier la réponse sourcée avec le principal
   indisponible et le message visible avec le RAG arrêté. Restaurer les services
   après chaque essai.

Pour la recette des logs, vérifier dans la destination prévue par le déploiement
qu'une requête réussie, un basculement LLM et une panne RAG produisent des entrées
structurées et consultables. Relever l'horodatage, le service, le résultat et la
durée si disponible. Conserver les résultats du script et ces extraits pour la
démo.

Le script vérifie le contrat actuel de `POST /ask` sur `main`. Si l'intégration N3
modifie ce contrat, adapter la méthode `ask` et les assertions de réponse.
