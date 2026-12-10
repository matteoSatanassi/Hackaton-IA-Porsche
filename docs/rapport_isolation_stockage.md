# Rapport - Isolation du stockage des vecteurs

**Date :** 2026-12-10  
**Branche :** b-n2  
**Projet :** Hackaton-IA-Porsche

---

## 📋 Objectif

Isoler le stockage des vecteurs dans un module séparé (`src/stockage.py`) pour permettre l'ajout futur d'une base vectorielle (pgvector) sans modifier `src/search.py`. Le comportement de la recherche doit rester **strictement identique**.

---

## ✅ État Git

```
On branch b-n2
Changes not staged for commit:
  modified:   src/search.py

Untracked files:
  docs/
  requirements.txt
  scripts/
  src/stockage.py
```

---

## 📝 Diff de src/search.py

```diff
 import json, re, numpy as np
 from sentence_transformers import SentenceTransformer
+from stockage import charger_stockage

 EMB = "sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2"
 SEUIL = 0.25

 chunks = [json.loads(l) for l in open("data/chunks.jsonl", encoding="utf-8")]
-V = np.load("data/vectors.npy")
+stockage = charger_stockage()
 modele = SentenceTransformer(EMB)
 TEXTES = [c["texte_index"].lower() for c in chunks]

@@ -35,7 +36,7 @@ for g in groupes.values():

 def search(q, k=5, categorie=None, voiture=None):
     voiture = voiture or voiture_demandee(q)
-    sem = V @ modele.encode([q], normalize_embeddings=True)[0]
+    sem = stockage.scores_sens(modele.encode([q], normalize_embeddings=True)[0])
     mots = [m for m in re.findall(r"\w+", q.lower()) if len(m) > 3 and m not in VIDES]
```

**Modifications :**
1. Ajout de l'import : `from stockage import charger_stockage`
2. Remplacement de `V = np.load("data/vectors.npy")` par `stockage = charger_stockage()`
3. Remplacement de `V @ modele.encode(...)` par `stockage.scores_sens(modele.encode(...))`

**Aucune autre modification** : seuils, poids 0.7/0.3, bonus procédure, filtres, révisions, ambiguïté restent inchangés.

---

## 📄 Contenu de src/stockage.py

```python
"""
Module de stockage des vecteurs pour la recherche RAG.

Pour passer à une base vectorielle (ex. pgvector), créer une classe avec la même
méthode scores_sens(vecteur_question), puis la renvoyer dans charger_stockage().
search.py n'a pas besoin d'être modifié.
"""

import numpy as np


class StockageNumpy:
    """Stockage des vecteurs avec NumPy."""
    
    def __init__(self, chemin="data/vectors.npy"):
        """Charge le tableau de vecteurs depuis le fichier .npy."""
        self.V = np.load(chemin)
    
    def scores_sens(self, vecteur_question):
        """
        Calcule les scores de similarité cosinus entre la question et tous les documents.
        
        Args:
            vecteur_question: Vecteur de la question (dimension 384)
            
        Returns:
            Tableau de scores (un par document, dans le même ordre que chunks.jsonl)
        """
        return self.V @ vecteur_question
    
    @property
    def taille(self):
        """Nombre de vecteurs stockés."""
        return len(self.V)


def charger_stockage():
    """
    Charge le stockage des vecteurs.
    
    Returns:
        Une instance de StockageNumpy (ou une classe compatible avec pgvector plus tard)
    """
    return StockageNumpy()
```

---

## 🔍 Comparaison avant/après

**Méthode :** Script `scripts/compare_search.py` qui teste 23 questions (20 de référence + 3 supplémentaires) et sauvegarde les résultats dans un fichier JSON.

**Commande :**
```bash
python scripts/compare_search.py /tmp/avant.json  # Avant modification
python scripts/compare_search.py /tmp/apres.json  # Après modification
diff -u /tmp/avant.json /tmp/apres.json
```

**Résultat :** ✅ **IDENTIQUE**

La commande `diff` n'a retourné **aucune différence**. Les 23 questions produisent exactement les mêmes résultats avec les mêmes scores.

---

## ✅ Tests pytest

**Commande :**
```bash
pytest tests/ -v -s
```

**Résultat :** ✅ **9 tests passés en 12.71s**

```
tests/test_n0.py::test_ssh_port_22 PASSED
tests/test_n0.py::test_sources_131_fichiers PASSED
tests/test_n0.py::test_llm_principal_repond PASSED
tests/test_n0.py::test_21_sources_reference_existent PASSED
tests/test_n1.py::test_recall_at_5 PASSED
tests/test_n1.py::test_resultats_contiennent_fichier_section PASSED
tests/test_n1.py::test_cas_limite_sans_reponse PASSED
tests/test_n1.py::test_cas_limite_question_ambigue PASSED
tests/test_n1.py::test_cas_limite_hors_corpus PASSED

============================== 9 passed in 12.71s ==============================
```

**Recall@5 :** 17/20 (85.0%) ✅

---

## 🎯 Conclusion

**Objectif atteint** : Le stockage des vecteurs est maintenant isolé dans `src/stockage.py` avec une architecture propre qui permet d'ajouter facilement une base vectorielle (pgvector) plus tard sans modifier `src/search.py`.

**Avantages :**
1. ✅ **Séparation des responsabilités** : la logique de recherche est découplée du stockage
2. ✅ **Extensibilité** : il suffit de créer une nouvelle classe avec la méthode `scores_sens()` et de la retourner dans `charger_stockage()`
3. ✅ **Rétrocompatibilité** : le comportement de la recherche est strictement identique
4. ✅ **Tests validés** : tous les tests passent avec un recall@5 de 17/20 (85%)

**Prochaine étape (future) :**
Pour migrer vers pgvector, il suffira de :
1. Créer une classe `StockagePgVector` avec la même méthode `scores_sens()`
2. Modifier `charger_stockage()` pour retourner cette nouvelle classe
3. `search.py` n'a **pas besoin d'être modifié**

---

## 📁 Fichiers créés/modifiés

**Nouveaux fichiers :**
- `src/stockage.py` - Module de stockage des vecteurs
- `scripts/compare_search.py` - Script de comparaison avant/après
- `requirements.txt` - Dépendances du projet
- `docs/taille_corpus.md` - Rapport d'analyse du corpus

**Fichier modifié :**
- `src/search.py` - Utilisation du nouveau module de stockage (3 lignes modifiées)

---

**Rapport généré le :** 2026-12-10  
**Environnement :** Python 3.13.18, .venv activé  
**Branche :** b-n2 (non commité)