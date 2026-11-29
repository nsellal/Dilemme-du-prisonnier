# Architecture du projet

## 1. Flux de données

    Stratégies codées ─┐
                       ├─> bronze/*.csv ─> silver/*.parquet ─> gold/warehouse.duckdb ─> Streamlit
    LLM (LM Studio) ───┘    (brut)          (OBT propre)        (dbt : staging →
                                                                 intermediate → marts)

## 2. Couches

| Couche | Emplacement | Contenu | Règle |
|---|---|---|---|
| Bronze | `bronze/*.csv` (versionnés) | Coups bruts, tels que produits par le moteur de partie et le LLM | Aucune transformation |
| Silver | `silver/*.parquet` | Une seule table (OBT) propre, typée, dédoublonnée, 1 ligne = 1 coup | Script `src/bronze_to_silver.py`, contrôles explicites |
| Gold | `gold/warehouse.duckdb` (non versionnée) | Modèles dbt : `staging` (vues), `intermediate` et `marts` (tables) | Reconstruite par `dbt build` |

## 3. Protocole expérimental

- **Matrice des gains** (Axelrod) : C/C → 3/3 ; D/C → 5/0 ; C/D → 0/5 ; D/D → 1/1.
- **Phase A** : 7 stratégies codées, toutes contre toutes (28 affrontements), 200 tours.
  - Always cooperate, Always defect, Tit for tat, Grim trigger, Random (graine fixe), Pavlov, Tit for two tats.
- **Phase B** : 6 profils IA contre les 7 stratégies codées (42 affrontements), 50 tours.
  - Neutre (référence), Empathique, Calculateur, Rancunier, Vengeur (2 D par trahison subie, puis retour à C), Imitation (on lui décrit Tit for tat).
- **Phase C** (optionnelle) : IA contre IA.
- **Le nombre de tours n'est pas annoncé** au LLM, pour éviter l'effet de fin de partie.
- **Historique montré au LLM** : les 10 derniers tours + un résumé (total des C/D adverses, scores).
- **Format de réponse** : ligne 1 = `C` ou `D` (seule ligne parsée), ligne 2 = justification. Paramètres : `temperature=0`, `max_tokens` ≈ 60, `reasoning_effort="none"`.
- **Modèle** : `google/gemma-4-e2b` via LM Studio.
- **Évaluation des prompts** :
  - taux de format respecté ;
  - fidélité au profil = % d'accord tour par tour avec une stratégie cible (Rancunier → Grim, Imitation → Tit for tat, Vengeur → stratégie « vengeur » codée comme référence) ;
  - score moyen.

## 4. Conventions

- **Identifiants déterministes** : les 12 premiers caractères du MD5 d'une concaténation de champs séparés par `|` (sans espace). Formules exactes à préciser à l'étape 5.
- **Horodatages** : UTC, ISO 8601 en bronze, timestamp Unix (secondes) en silver.
- **Aléa** : `random.Random(<id déterministe>)`, pour que les runs soient reproductibles.
- **Chemins** : construits depuis `Path(__file__)` dans `src/config.py`.

## 5. Formats des fichiers

À compléter aux étapes 5 (bronze) et 6 (silver).

## 6. Modèles dbt

À compléter aux étapes 7 et 8.

## 7. Arborescence

À compléter quand la structure sera en place.
