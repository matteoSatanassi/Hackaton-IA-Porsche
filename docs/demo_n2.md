# Démonstration Niveau 2 — Assistant RAG avec vérification anti-hallucination

**Date :** 2026-12-10 17:15:04

---

## 1. Cinq questions techniques

### Question 1 : Quelle est la puissance maximale du moteur de la Mistral M26 ?

**Statut :** ok  
**Durée :** 1.08s  
**Confiance :** 0.717  
**LLM utilisé :** principal

**Réponse :**
> La puissance maximale du moteur de la Mistral M26 est de 410 kW (557 ch) à 6 900 tr/min. Cette valeur est confirmée par le rapport de banc d'essai de mars 2026 et correspond à la valeur de bridage BoP 2026 du règlement technique.

**Sources citées :**

- 📄 `moteur_V8T_specifications.md`
  > Puissance maximale | 410 kW (557 ch) à 6 900 tr/min...
- 📄 `rapport_banc_V8T_2026-03.pdf`
  > La puissance maximale mesurée est de 410 kW à 6 900 tr/min, conforme à la valeur de bridage BoP 2026...
- 📄 `reglement_technique_extraits_2026.pdf`
  > Mistral M26 | 1 285 kg | 410 kW | 8...

**Sources attendues (référence) :** moteur_V8T_specifications.md

---

### Question 2 : Quel liquide de frein et quelle périodicité de purge pour la Mistral ?

**Statut :** ok  
**Durée :** 0.89s  
**Confiance :** 0.771  
**LLM utilisé :** principal

**Réponse :**
> Pour la Mistral M26, le liquide de frein utilisé est du DOT 5.1 et la périodicité de purge est toutes les 4 heures de roulage et avant chaque meeting. Le passage au DOT 5.1 a été acté par la note de service NS-2026-004 (révision C de la procédure de purge).

**Sources citées :**

- 📄 `purge_freins_Mistral_revC.pdf`
  > Liquide
DOT 5.1
Périodicité
toutes les 4 heures de roulage et avant chaque meeting...
- 📄 `note_service_liquide_frein_DOT51.md`
  > À compter du 03/02/2026, toutes les voitures de l'écurie utilisent exclusivement du liquide de frein...

**Sources attendues (référence) :** purge_freins_Mistral_revC.pdf

---

### Question 3 : Que signifie le code défaut E214 sur la Mistral ?

**Statut :** ok  
**Durée :** 1.30s  
**Confiance :** 0.753  
**LLM utilisé :** principal

**Réponse :**
> Le code défaut E214 sur la Mistral M26 signifie : « Wastegate gauche : position hors plage ». La cause probable est un « Actionneur ou tige déréglée ». L'action recommandée est de « Recalibrer les wastegates (procédure PRO-M26-TURBO-02) ». Ce code est propre à la Mistral M26. La procédure de calibration des wastegates (réf. PRO-M26-TURBO-02) consiste à : mettre le moteur à l'arrêt, clé sur ON, brancher le logiciel de diagnostic ECR-Diag, lancer « Calibration wastegate », vérifier que la course mesurée est de 18,0 ± 0,5 mm, et si la course est hors tolérance, régler la longueur de tige de l'actionneur. Il faut ensuite effacer le code E214, rouler en essai et vérifier la pression de suralimentation à 1,45 bar maximum.

**Sources citées :**

- 📄 `codes_defaut_ECU_M5_Mistral.pdf`
  > E214 | Wastegate gauche : position hors plage | Actionneur ou tige déréglée | Recalibrer les wastega...
- 📄 `codes_defaut_ECU_M5_Mistral.pdf`
  > Les codes E214 et E305 sont propres à cette voiture....
- 📄 `turbo_wastegate_calibration.html`
  > Procédure applicable aux V8T de la Mistral M26 après remplacement d'un turbo ou apparition du code E...
- 📄 `turbo_wastegate_calibration.html`
  > Vérifier que la course mesurée est de 18,0 ± 0,5 mm....
- 📄 `turbo_wastegate_calibration.html`
  > Effacer le code E214, rouler en essai et vérifier la pression de suralimentation à 1,45 bar maximum....

**Sources attendues (référence) :** codes_defaut_ECU_M5_Mistral.pdf

---

### Question 4 : Quel est le débit maximal de ravitaillement ?

**Statut :** ok  
**Durée :** 0.38s  
**Confiance :** 0.488  
**LLM utilisé :** principal

**Réponse :**
> Le débit maximal de ravitaillement est de 12 L/s.

**Sources citées :**

- 📄 `securite_ravitaillement_procedure.md`
  > Débit maximal de ravitaillement : 12 L/s....

**Sources attendues (référence) :** securite_ravitaillement_procedure.md

---

### Question 5 : Quels extincteurs doit-on avoir au stand ?

**Statut :** ok  
**Durée :** 0.90s  
**Confiance :** 0.56  
**LLM utilisé :** principal

**Réponse :**
> Au stand, on doit disposer de : 2 extincteurs à poudre ABC de 6 kg et 1 extincteur CO2 de 2 kg (électronique). Les extincteurs de 6 kg doivent être placés à moins de 5 mètres du ravitaillement. Le contrôle des extincteurs est annuel, avec une étiquette de vérification visible.

**Sources citées :**

- 📄 `extincteurs_stand_consignes.md`
  > Extincteurs de stand | 2 extincteurs à poudre ABC de 6 kg + 1 extincteur CO2 de 2 kg (électronique)...
- 📄 `extincteurs_stand_consignes.md`
  > Contrôle | annuel, étiquette de vérification visible...
- 📄 `schema_evacuation_stand.png`
  > Les extincteurs de 6 kg sont à moins de 5 mètres du ravitaillement....
- 📄 `securite_ravitaillement_procedure.md`
  > Deux extincteurs poudre de 6 kg à moins de 5 mètres, un opérateur dédié....

**Sources attendues (référence) :** extincteurs_stand_consignes.md

---

## 2. Question hors corpus

### Question : Quelle est la recette de la ratatouille provençale ?

**Statut :** je_ne_sais_pas  
**Durée :** 0.08s  
**Confiance :** None

**Réponse :**
> Je ne sais pas sur la base des documents fournis.

---

## 3. Démonstration du fallback LLM

Test avec une URL invalide pour le LLM principal (uniquement dans ce processus).

### Question : Quelle est la puissance maximale du moteur de la Mistral M26 ?

**Configuration :** LLM_BASE_URL remplacée par une adresse invalide

**Statut :** degrade  
**LLM utilisé :** None  
**Durée :** 45.22s

**Réponse :**
> Les services LLM sont indisponibles (timeout). Voici les passages trouvés :...

❌ **Les deux LLM ont échoué** (statut dégradé).

---

## 4. Résumé des critères de succès

- **Questions techniques :** 5/5 répondues correctement, 0/5 en « je ne sais pas »
- **Question hors corpus :** statut = je_ne_sais_pas
- **Fallback LLM :** non démontré (voir section 3)
- **Aucune réponse inventée :** vérification anti-hallucination active sur toutes les réponses

### Statistiques

- **Durée moyenne (questions techniques) :** 0.91s
- **Durée totale (6 questions) :** 49.86s
- **LLM principal utilisé :** 5 fois
- **LLM secours utilisé :** 0 fois

---


**Démonstration terminée.**
