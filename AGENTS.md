# AGENTS.md — Dilemme du prisonnier

Guide de travail du projet, pour tout lecteur ou agent IA.

## 1. Objectif

Rejouer le tournoi d'Axelrod (1981) sur le dilemme du prisonnier itératif : des stratégies codées, puis des agents IA locaux définis par des prompts. Un pipeline ETL complet (bronze → silver → gold) produit un jeu de données original, analysé dans une application Streamlit.

## 2. Avancement

| # | Étape | Statut |
|---|---|---|
| 1 | Cadrage : énoncé, décisions de conception | fait |
| 2 | Environnement : repo, venv, requirements, documentation | fait |
| 3 | Premier appel au LLM (`test_llm.py`) | fait |
| 4 | Stratégies codées + moteur de partie + prompts | fait |
| 5 | Runs → bronze | fait |
| 6 | Bronze → silver (Parquet) | fait |
| 7 | dbt : staging, intermediate + tests | fait |
| 8 | dbt : marts + tests | fait |
| 9 | Application Streamlit | fait |
| 10 | README + synthèse des résultats | fait |
| 11 | Phase C : IA contre IA (run, mart, onglet) | fait |

## 3. Environnement et installation

- macOS (Apple Silicon), Python 3.14, LM Studio (serveur sur `http://localhost:1234/v1`).
- Modèle : `google/gemma-4-e2b`.

Toutes les commandes se lancent depuis la racine du projet :

    python3.14 -m venv .venv
    source .venv/bin/activate
    pip install -r requirements.txt

## 4. Lancer les scripts

Depuis la racine, venv activé, dans cet ordre :

| Commande | Rôle | Produit |
|---|---|---|
| `python src/test_llm.py` | Vérifie que LM Studio répond (à lancer avant un run) | rien (affichage) |
| `python src/run_coded.py` | Phase A : régénère tout, écriture atomique | `bronze/coded_moves.csv` |
| `caffeinate -i python src/run_llm.py` | Phase B : reprenable, ajoute sans rien écraser ; `--limit N` pour un essai | `bronze/llm_moves.csv` |
| `caffeinate -i python src/run_ai_vs_ai.py` | Phase C : IA contre IA, reprenable ; `--limit N` pour un essai | `bronze/ai_vs_ai_moves.csv` |
| `python src/bronze_to_silver.py` | Empile, type, dédoublonne, contrôle | `silver/moves.parquet` |
| `dbt build --profiles-dir .` | Modèles dbt et tests (60 PASS) | `gold/warehouse.duckdb` |
| `streamlit run dashboard/dashboard.py` | Rapport interactif (2 pages : analyse, ingénierie des données) | — |

Les CSV bronze sont versionnés : on peut partir directement de `bronze_to_silver.py` sans LM Studio.

## 5. Choix techniques à respecter

Détails dans `documentation/ARCHITECTURE.md`. En résumé :
- Architecture en médaillon : bronze (CSV bruts, aucune transformation) → silver (une seule table Parquet, l'OBT) → gold (DuckDB construite par dbt).
- Marts dbt : un mart ne contient que le calcul propre à sa question (filtre spécifique, `GROUP BY`, agrégats). Tout ce qui se répète d'un mart à l'autre (colonne dérivée, filtre commun, jointure) va dans `int_moves` ou en staging. Les clés des marts passent par la macro `make_key([...])`, jamais par une concaténation écrite à la main.
- LLM : `temperature=0`, `reasoning_effort="none"`, réponse contrainte (ligne 1 = `C` ou `D`, ligne 2 = justification).
- Prompts versionnés dans `src/prompts.py` : on ne modifie jamais un prompt existant, on en crée une nouvelle version.
- Tout aléa passe par une graine fixe (`random.Random(<id>)`), pour que les runs soient reproductibles.
- Scripts LLM reprenables : chaque partie est écrite une fois terminée (avec `flush()`), les parties déjà présentes sont ignorées.
- Chemins construits depuis `Path(__file__)`, jamais de chemin absolu en dur.

## 6. Règles git

1. `git pull` avant de commencer et juste avant chaque `git push`.
2. Un commit par étape validée, uniquement du code qui fonctionne.
3. Jamais de fichier de résultats incomplet.
4. Messages de commit en français, qui décrivent le *quoi*.
5. Pas de `git push --force` sur `main`.
6. Jamais de secrets, `.env`, `CLAUDE.md` ni `*.duckdb` dans git.
