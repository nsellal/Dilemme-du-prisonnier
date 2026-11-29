# AGENTS.md — Dilemme du prisonnier

Guide de travail du projet, pour tout lecteur ou agent IA.

## 1. Objectif

Rejouer le tournoi d'Axelrod (1981) sur le dilemme du prisonnier itératif : des stratégies codées, puis des agents IA locaux définis par des prompts. Un pipeline ETL complet (bronze → silver → gold) produit un jeu de données original, analysé dans une application Streamlit.

## 2. Avancement

| # | Étape | Statut |
|---|---|---|
| 1 | Cadrage : énoncé, décisions de conception | fait |
| 2 | Environnement : repo, venv, requirements, documentation | en cours |
| 3 | Premier appel au LLM (`test_llm.py`) | à faire |
| 4 | Stratégies codées + moteur de partie + prompts | à faire |
| 5 | Runs → bronze | à faire |
| 6 | Bronze → silver (Parquet) | à faire |
| 7 | dbt : staging, intermediate + tests | à faire |
| 8 | dbt : marts + tests | à faire |
| 9 | Application Streamlit | à faire |
| 10 | README + synthèse des résultats | à faire |

## 3. Environnement et installation

- macOS (Apple Silicon), Python 3.14, LM Studio (serveur sur `http://localhost:1234/v1`).
- Modèle : `google/gemma-4-e2b`.

Toutes les commandes se lancent depuis la racine du projet :

    python3.14 -m venv .venv
    source .venv/bin/activate
    pip install -r requirements.txt

## 4. Lancer les scripts

À compléter au fil des étapes.

## 5. Choix techniques à respecter

Détails dans `documentation/ARCHITECTURE.md`. En résumé :
- Architecture en médaillon : bronze (CSV bruts, aucune transformation) → silver (une seule table Parquet, l'OBT) → gold (DuckDB construite par dbt).
- LLM : `temperature=0`, `reasoning_effort="none"`, réponse contrainte (ligne 1 = `C` ou `D`, ligne 2 = justification).
- Prompts versionnés dans `src/prompts.py` : on ne modifie jamais un prompt existant, on en crée une nouvelle version.
- Tout aléa passe par une graine fixe (`random.Random(<id>)`), pour que les runs soient reproductibles.
- Scripts reprenables : écriture ligne par ligne, les lignes déjà présentes sont ignorées.
- Chemins construits depuis `Path(__file__)`, jamais de chemin absolu en dur.

## 6. Règles git

1. `git pull` avant de commencer et juste avant chaque `git push`.
2. Un commit par étape validée, uniquement du code qui fonctionne.
3. Jamais de fichier de résultats incomplet.
4. Messages de commit en français, qui décrivent le *quoi*.
5. Pas de `git push --force` sur `main`.
6. Jamais de secrets, `.env`, `CLAUDE.md` ni `*.duckdb` dans git.
