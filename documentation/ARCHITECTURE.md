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

### Bronze : `bronze/coded_moves.csv` (phase A) et `bronze/llm_moves.csv` (phases B et C)

Mêmes colonnes dans les deux fichiers. Grain : 1 ligne = 1 coup d'un joueur (2 lignes par tour).
Clé unique : `(game_id, round, position)`.

| Colonne | Contenu |
|---|---|
| `game_id` | MD5 tronqué à 12 caractères de `phase\|joueur_a\|joueur_b\|model` |
| `phase` | `A`, `B` ou `C` |
| `round` | numéro du tour, à partir de 1 |
| `position` | `a` ou `b` (distingue les deux joueurs quand ils portent le même nom) |
| `player`, `opponent` | nom de la stratégie ou `prompt_id` |
| `player_type`, `opponent_type` | `strategy` ou `llm` |
| `move`, `opponent_move` | coups joués (`C` / `D`) |
| `payoff`, `score` | gain du tour, score cumulé du joueur |
| `played_at` | horodatage UTC, ISO 8601 |
| `model`, `prompt_id`, `prompt_text`, `history_shown`, `raw_output`, `move_parsed`, `justification`, `response_time` | lignes d'un joueur LLM uniquement, vide sinon |

- `move` = coup réellement joué ; `move_parsed` = coup lu dans la réponse, vide si inexploitable (on joue alors `D` par défaut).
- `coded_moves.csv` est régénéré entièrement, avec écriture atomique ; `llm_moves.csv` est en ajout seul, reprenable.

### Silver : `silver/moves.parquet` (OBT)

Mêmes colonnes et même grain que le bronze. Les deux fichiers sont empilés, puis :
- types : `round`, `payoff`, `score`, `played_at` en `int64` ; `response_time` en `float64` ; le reste en texte ;
- cellules vides converties en `null` ;
- `played_at` converti en timestamp Unix (secondes, UTC) ;
- dédoublonnage sur la clé, en gardant la ligne la plus récente.

Contrôles bloquants : parties complètes, coups dans `{C, D}`, gains conformes à la matrice, score égal à la somme cumulée des gains.

## 6. Modèles dbt

À compléter aux étapes 7 et 8.

## 7. Arborescence

À compléter quand la structure sera en place.
