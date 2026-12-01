# Tableau de bord Streamlit

Rapport interactif du projet : il répond à la question centrale, **quel est l'impact
de l'IA, et que peut-on en déduire par rapport aux stratégies codées ?**

## Lancer le tableau de bord

Depuis la racine du projet, venv activé, après un `dbt build` (la base gold doit exister) :

```
streamlit run dashboard/dashboard.py
```

La commande se lance **depuis la racine** : Streamlit y trouve le thème
`.streamlit/config.toml` (charte claire, `primaryColor = "#1F3A5F"`).

## Données lues

- Base : `gold/warehouse.duckdb`, chemin lu dans `src/config.py` (`WAREHOUSE_PATH`).
  Le script ajoute `src/` au chemin d'import pour y accéder.
- Connexion DuckDB en **lecture seule**. Le tableau de bord ne fait aucun calcul métier lourd :
  il lit les marts dbt et se contente de filtrer et d'arrondir.
- Tables utilisées :

| Table | Rôle |
|---|---|
| `marts.mart_strategy_ranking` | classement des stratégies codées (phase A) |
| `marts.mart_prompt_evaluation` | évaluation des prompts (format, fidélité, score) |
| `marts.mart_profile_vs_strategy` | chaque profil IA face à chaque stratégie |
| `marts.mart_round_dynamics` | comportement tour par tour |
| `marts.mart_ai_vs_coded` | classement commun IA et stratégies codées |
| `marts.mart_outcomes` | répartition des issues CC / CD / DC / DD |
| `marts.mart_ai_vs_ai` | profils IA les uns contre les autres (phase C) |
| `intermediate.int_moves` | nombre de coups et de parties, rejeu d'une partie |

## Barre latérale (filtres)

- **Expérience** : modèle, versions de prompt.
- **Joueurs** : profils IA, présélection et liste des stratégies adverses.
- **Stratégies codées** : les observer entre elles (phase A) ou face à l'IA (phase B).
- **Horizon** : plage de tours.
- **Affichage** : indicateurs des cartes, baseline Always defect, tables de données.

## Indicateurs clés (en haut)

Parties jouées, format de réponse respecté, **baseline Always defect** (sur les
50 premiers tours, même horizon que l'IA), meilleure stratégie codée, meilleur
profil IA (écart à la baseline).

## Onglets

Un onglet = une question métier. Chaque graphique est présenté dans une **carte** :
titre, description, graphique, analyse et conclusion **calculées** (jamais écrites
en dur), source et filtres appliqués.

| Onglet | Question | Source principale |
|---|---|---|
| Tournoi des stratégies | Quelle stratégie codée gagne le tournoi ? | `mart_strategy_ranking` |
| Évaluation des prompts | Les profils IA suivent-ils leur prompt ? | `mart_prompt_evaluation` |
| Profil × adversaire | Comment chaque profil IA s'en sort-il face à chaque stratégie ? | `mart_profile_vs_strategy` |
| Au fil des tours | Comment le comportement évolue-t-il au fil des tours ? | `mart_round_dynamics` |
| IA contre code | L'IA fait-elle mieux que les stratégies codées ? | `mart_ai_vs_coded` |
| Équilibre de Nash | Qui reste coincé dans l'équilibre de Nash ? | `mart_outcomes` |
| IA contre IA | Comment les profils IA se comportent-ils entre eux ? | `mart_ai_vs_ai` |
| Rejouer une partie | Que pense l'IA, tour par tour ? | `int_moves` |

## Ajouter un onglet

1. Créer le mart dbt qui répond à la question (voir `documentation/ARCHITECTURE.md`).
2. Le charger dans la section « Données » avec `requete(...)`.
3. Ajouter le nom de l'onglet dans `st.tabs([...])`, puis un bloc `with onglets[i]:`
   qui appelle `en_tete(...)` et une ou plusieurs `carte(...)`.

## Page « Ingénierie des données »

Fichier : `dashboard/pages/ingenierie_des_donnees.py`. Streamlit transforme chaque
fichier du dossier `pages/` en page, accessible dans la barre latérale : la commande
de lancement ne change pas.

| Section | Contenu | Source des chiffres |
|---|---|---|
| 1. Vue d'ensemble du flux | lignes par couche, schéma du pipeline | CSV bronze, Parquet silver, `int_moves` |
| 2. Architecture en médaillon | rôle, règle et briques de chaque couche | texte + captures |
| 3. Lineage dbt | graphe source → staging → intermediate → marts | `target/manifest.json` |
| 4. Les marts | question, grain et nombre de lignes de chaque mart | manifest + base gold |
| 5. Qualité des données | étapes et tests du dernier `dbt build` | `target/run_results.json` |
| 6. Choix d'architecture | chaque choix et sa justification | texte |

Le lineage et les tests sont lus dans `target/`, écrit par dbt (non versionné) :
lancer `dbt build --profiles-dir .` avant d'ouvrir la page.

### Captures d'écran

Dans `dashboard/images/` (versionnées). Une capture absente est remplacée par un
encadré indiquant le fichier attendu.

| Fichier | Contenu |
|---|---|
| `arborescence.png` | explorateur VS Code (affichée sur 300 px de large) |
| `bronze_csv.png` | premières lignes de `bronze/llm_moves.csv` |
| `mart_sql.png` | le SQL d'un mart |
| `mart_yml.png` | le YAML (description + tests) d'un mart |
| `dbt_build.png` | fin de la sortie de `dbt build` |

## Conventions

- Taux stockés entre 0 et 1 dans les marts, arrondis seulement à l'affichage.
- Plotly, `width="stretch"` (pas `use_container_width`, déprécié), pas d'emojis.
- Cartes de chaleur centrées sur la moyenne (rouge / gris / marine).
