# Hackathon IA & Automobile — RAG ECR

RAG opérationnel sur corpus technique automobile (131 documents).

## Lancer l'API

```bash
source ../ecr-rag/.venv/bin/activate
python3 src/api.py
```

API disponible sur `http://localhost:8000`

## Lancer les tests

```bash
pytest tests/ -v -s
```

**Résultat :** 9/9 tests passés (N0 + N1)

## Recall@5

**17/20 (85%)** sur les 20 questions de référence.

Cas limites gérés : question sans réponse, ambiguïté véhicule, hors-corpus.

---

## Branche `amelioration/lyne-metadonnees-decoupage` — à analyser avant fusion

Objectif : rendre les métadonnées et le découpage plus fiables, et supprimer un réglage fait sur
mesure pour les questions de test. **La recherche hybride (embeddings + mots) est conservée.**

| Fichier | Changement | Pourquoi |
|---|---|---|
| `src/meta.py` | Lecture de l'**en-tête** des documents (Réf., Révision, Date, Véhicule), nom de fichier en secours | Plus fiable que le nom : voiture « non_precise » passe de 71 à 16 documents. Ajoute la date et la référence pour les citations |
| `src/meta.py` | Voiture multiple possible (ex. `Mistral, Sirocco` pour BoP_notes) ; TSB = fiabilité `haute` | Le TSB-014 corrige le manuel rév. 1 |
| `src/extract.py` | Tableaux HTML et PDF reconstruits ligne par ligne `a \| b \| c` | Avant, chaque cellule finissait sur sa propre ligne : on perdait le lien « Mistral M26 → 140 N·m » |
| `src/extract.py` | Découpage **par section** (titres), puis paragraphes, max ~1000 caractères | Avant : 131 chunks pour 131 fichiers (≈ 1 document = 1 chunk). Après : 180 chunks plus précis |
| `src/extract.py` | Cache seulement pour les PNG | Les autres formats sont relus (rapide) : une amélioration de l'extraction s'applique tout de suite |
| `src/search.py` | **Suppression du bonus ×1,15** « procédure si la question contient couple/roue/pneu » | Réglé en regardant les questions de test → risque de surapprentissage |
| `src/search.py` | Poids par fiabilité (haute ×1,1, faible ×0,6, hors sujet ×0,5) et révision remplacée ×0,8 | Règle générale, valable pour toutes les questions |
| `src/search.py` | Documents hors sujet exclus sans filtre explicite ; 2 chunks max par fichier ; ambiguïté plus fiable | Moins de bruit, sources variées |
| `tests/test_n0.py` | Le test SSH vise la **prod** (`PROD_HOST`) au lieu de 127.0.0.1 | L'ancien test vérifiait la dev elle-même |
| `tests/conftest.py` | Chemin du projet calculé automatiquement | Les tests marchent dans n'importe quel clone |
| `tests/test_n1.py` | 5 nouveaux tests : top1/top3, ambiguïté stricte, revC avant revB, brouillon après procédure, hors sujet écarté | Vérifier les pièges du corpus |

### Pour tester la branche

```bash
python3 src/extract.py      # régénère data/chunks.jsonl (les PNG restent en cache, pas d'appel LLM)
python3 src/index.py        # recalcule data/vectors.npy
pytest tests/ -v -s         # comparer avec main : recall@5, top1, top3
```

### Réglages à comparer (sans modifier le code)

```bash
TAILLE_CHUNK=1000 python3 src/extract.py && python3 src/index.py   # taille max d'un chunk (défaut 1000)
BONUS_PROCEDURE=1 pytest tests/test_n1.py -s                       # réactive l'ancien bonus x1,15
```
Premier essai (chunks de 1000, sans bonus) : recall@5 16/20, top1 13/20, top3 16/20 (main : 17/20).
Ratés : Q03 et Q19 (questions que l'ancien bonus favorisait : « roue », « couverture »), Q07 et Q18
(petits chunks « titre + en-tête » sans contenu → corrigé : un morceau de moins de 300 caractères est
rattaché au contenu qui suit).

⚠️ Les seuils (`SEUIL = 0.25`, score max `0.30`) ont été réglés sur les anciens chunks.
Avec des chunks plus petits, vérifier que les cas limites passent toujours.
