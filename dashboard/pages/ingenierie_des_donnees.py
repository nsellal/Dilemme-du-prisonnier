"""Page « Ingénierie des données » : le pipeline, le lineage dbt et les choix d'architecture.

Les chiffres (lignes par couche, lineage, tests) sont lus dans les fichiers du projet
et dans la base gold : la page reste juste si le pipeline change.
Les captures d'écran sont dans dashboard/images/ ; une capture absente est signalée
par un encadré au lieu de faire planter la page.
"""

import json
import sys
from pathlib import Path

import duckdb
import pandas as pd
import streamlit as st

# Le script est dans dashboard/pages/ : on remonte de deux niveaux pour trouver src/
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "src"))
from config import (AI_VS_AI_MOVES_PATH, CODED_MOVES_PATH, LLM_MOVES_PATH, ROOT_DIR, SILVER_PATH,
                    WAREHOUSE_PATH)

st.set_page_config(page_title="Ingénierie des données", layout="wide")

IMAGES_DIR = Path(__file__).resolve().parents[1] / "images"
MANIFEST_PATH = ROOT_DIR / "target" / "manifest.json"
RUN_RESULTS_PATH = ROOT_DIR / "target" / "run_results.json"

# Couleurs du graphe de lineage, une par couche (charte du tableau de bord)
COULEURS_COUCHE = {"source": "#B08D57", "staging": "#8A9BB0", "intermediate": "#4F6D8F", "marts": "#1F3A5F"}


# ---------------------------------------------------------------------------
# Fonctions utilitaires
# ---------------------------------------------------------------------------
@st.cache_data
def requete(sql):
    """Exécute une requête DuckDB en lecture seule sur la base gold."""
    with duckdb.connect(str(WAREHOUSE_PATH), read_only=True) as con:
        return con.execute(sql).df()


@st.cache_data
def lire_json(chemin):
    """Lit un fichier JSON produit par dbt (None s'il n'existe pas)."""
    chemin = Path(chemin)
    return json.loads(chemin.read_text()) if chemin.exists() else None


def capture(nom, legende, largeur="stretch"):
    """Affiche une capture d'écran, ou un encadré si le fichier manque."""
    chemin = IMAGES_DIR / nom
    if chemin.exists():
        st.image(str(chemin), caption=legende, width=largeur)
    else:
        st.info(f"Capture attendue : `dashboard/images/{nom}` ({legende})")


def nb(n):
    """Entier avec une espace comme séparateur de milliers."""
    return f"{int(n):,}".replace(",", " ")


# ---------------------------------------------------------------------------
# En-tête
# ---------------------------------------------------------------------------
st.title("Ingénierie des données")
st.markdown("Comment le jeu de données est produit, transformé et contrôlé, de la partie jouée au graphique.")

# ---------------------------------------------------------------------------
# 1. Vue d'ensemble du flux
# ---------------------------------------------------------------------------
st.header("1. Vue d'ensemble du flux")
st.caption("Pipeline ETL en architecture médaillon : chaque couche a un rôle et une seule règle.")

# Fichiers bronze présents : comptés, pas écrits en dur
fichiers_bronze = [p for p in (CODED_MOVES_PATH, LLM_MOVES_PATH, AI_VS_AI_MOVES_PATH) if p.exists()]
n_bronze = sum(requete(f"select count(*) as n from read_csv_auto('{p}')")["n"].iloc[0] for p in fichiers_bronze)
n_silver = requete(f"select count(*) as n from read_parquet('{SILVER_PATH}')")["n"].iloc[0]
n_int = requete("select count(*) as n from intermediate.int_moves")["n"].iloc[0]
n_marts = requete("select count(*) as n from information_schema.tables where table_schema = 'marts'")["n"].iloc[0]

k = st.columns(4)
k[0].metric("Bronze", f"{nb(n_bronze)} lignes", f"{len(fichiers_bronze)} CSV bruts", delta_color="off", border=True)
k[1].metric("Silver", f"{nb(n_silver)} lignes", "1 OBT Parquet", delta_color="off", border=True)
k[2].metric("Gold (intermediate)", f"{nb(n_int)} lignes", "int_moves", delta_color="off", border=True)
k[3].metric("Gold (marts)", f"{n_marts} tables", "une par question métier", delta_color="off", border=True)

st.graphviz_chart("""
digraph {
  rankdir=LR; bgcolor="transparent";
  node [shape=box, style="rounded,filled", fontname="Helvetica", fontsize=11, color="#C9CED6"];
  edge [color="#8A9BB0", fontname="Helvetica", fontsize=9];
  strat [label="Stratégies codées\\n(strategies.py, game.py)", fillcolor="#F3EBDD"];
  llm   [label="LLM local\\nLM Studio · Gemma 4 E2B", fillcolor="#F3EBDD"];
  bronze [label="BRONZE\\nbronze/*.csv\\ndonnées brutes", fillcolor="#E9D9BC"];
  silver [label="SILVER\\nsilver/moves.parquet\\nOBT propre et typée", fillcolor="#DCE3EC"];
  gold   [label="GOLD\\ngold/warehouse.duckdb\\nstaging → intermediate → marts", fillcolor="#C3D0E0"];
  dash   [label="DASHBOARD\\nStreamlit + Plotly", fillcolor="#FFFFFF"];
  strat -> bronze [label="run_coded.py"];
  llm   -> bronze [label="run_llm.py\\nrun_ai_vs_ai.py"];
  bronze -> silver [label="bronze_to_silver.py\\n(pandas)"];
  silver -> gold   [label="dbt build\\n(dbt-duckdb)"];
  gold   -> dash   [label="lecture seule"];
}
""", width="stretch")

# ---------------------------------------------------------------------------
# 2. Architecture en médaillon
# ---------------------------------------------------------------------------
st.header("2. Architecture en médaillon")
couches = pd.DataFrame([
    ["Bronze", "bronze/*.csv (versionnés)", "Coups tels que produits par les scripts de partie",
     "Aucune transformation à l'écriture", "Python (csv), une partie écrite d'un bloc avec flush()"],
    ["Silver", "silver/moves.parquet", "OBT : 1 ligne = 1 coup d'un joueur, typée, dédoublonnée",
     "Contrôles explicites (parties complètes, coups, gains, scores)", "pandas, Parquet"],
    ["Gold", "gold/warehouse.duckdb (non versionné)", "Vues staging, tables intermediate et marts",
     "Reconstruite à chaque dbt build", "dbt-core + dbt-duckdb, DuckDB"],
], columns=["Couche", "Emplacement", "Contenu", "Règle", "Briques"])
st.dataframe(couches, width="stretch", hide_index=True)

col1, col2 = st.columns(2)
with col1:
    capture("arborescence.png", "Arborescence du projet dans VS Code", largeur=300)
with col2:
    capture("bronze_csv.png", "Un fichier bronze : les données brutes")

# ---------------------------------------------------------------------------
# 3. Lineage dbt
# ---------------------------------------------------------------------------
st.header("3. Lineage dbt")
st.caption("Graphe généré à partir de target/manifest.json, le fichier écrit par dbt à chaque build : "
           "il suit automatiquement les dépendances déclarées avec ref() et source().")

manifest = lire_json(MANIFEST_PATH)
if manifest is None:
    st.warning("target/manifest.json introuvable : lancez `dbt build --profiles-dir .` depuis la racine.")
else:
    # Nœuds : la source silver et les modèles dbt, colorés selon leur couche
    modeles = {cle: n for cle, n in manifest["nodes"].items() if n["resource_type"] == "model"}
    lignes = ['digraph { rankdir=LR; bgcolor="transparent";',
              'node [shape=box, style="rounded,filled", fontname="Helvetica", fontsize=11, fontcolor="white"];',
              'edge [color="#8A9BB0"];']
    for cle, s in manifest["sources"].items():
        lignes.append(f'"{cle}" [label="source\\n{s["source_name"]}.{s["name"]}", '
                      f'fillcolor="{COULEURS_COUCHE["source"]}"];')
    for cle, n in modeles.items():
        lignes.append(f'"{cle}" [label="{n["name"]}\\n({n["config"]["materialized"]})", '
                      f'fillcolor="{COULEURS_COUCHE.get(n["schema"], "#8A9BB0")}"];')
    # Arêtes : une par dépendance (parent -> modèle)
    for cle, n in modeles.items():
        for parent in n["depends_on"]["nodes"]:
            lignes.append(f'"{parent}" -> "{cle}";')
    lignes.append("}")
    st.graphviz_chart("\n".join(lignes), width="stretch")

    st.markdown("- **staging** (vue) : clé unique, `trim`, typage, colonnes lisibles.\n"
                "- **intermediate** (table) : toutes les colonnes dérivées réutilisables "
                "(rétorsion, pardon, issue du tour, gain adverse…), lues par tous les marts.\n"
                "- **marts** (tables) : une question métier chacun, un `GROUP BY` sur l'intermediate.")

# ---------------------------------------------------------------------------
# 4. Les marts
# ---------------------------------------------------------------------------
st.header("4. Les marts : une table par question métier")
QUESTIONS = {
    "mart_strategy_ranking": "Quelle stratégie codée gagne le tournoi ?",
    "mart_prompt_evaluation": "Les profils IA suivent-ils leur prompt ?",
    "mart_profile_vs_strategy": "Comment chaque profil s'en sort-il face à chaque stratégie ?",
    "mart_round_dynamics": "Comment le comportement évolue-t-il au fil des tours ?",
    "mart_ai_vs_coded": "L'IA fait-elle mieux que les stratégies codées ?",
    "mart_outcomes": "Qui reste coincé dans l'équilibre de Nash ?",
    "mart_ai_vs_ai": "Comment les profils IA se comportent-ils entre eux ?",
}
if manifest is not None:
    marts = []
    for n in modeles.values():
        if n["schema"] != "marts":
            continue
        # Le grain est noté dans la description du modèle, après « 1 ligne = »
        grain = n["description"].split("1 ligne =")[-1].strip(" .") if "1 ligne =" in n["description"] else ""
        n_lignes = requete(f"select count(*) as n from marts.{n['name']}")["n"].iloc[0]
        marts.append([n["name"], QUESTIONS.get(n["name"], ""), grain, int(n_lignes)])
    st.dataframe(pd.DataFrame(marts, columns=["Mart", "Question métier", "Grain (1 ligne =)", "Lignes"]),
                 width="stretch", hide_index=True)

col1, col2 = st.columns(2)
with col1:
    capture("mart_sql.png", "Le SQL d'un mart : un filtre, un GROUP BY, des agrégats")
with col2:
    capture("mart_yml.png", "Le fichier YAML d'un mart : description et tests")

# ---------------------------------------------------------------------------
# 5. Qualité des données
# ---------------------------------------------------------------------------
st.header("5. Qualité des données")
resultats = lire_json(RUN_RESULTS_PATH)
if resultats is None:
    st.warning("target/run_results.json introuvable : lancez `dbt build --profiles-dir .`.")
else:
    res = pd.DataFrame([{"type": r["unique_id"].split(".")[0], "statut": r["status"]}
                        for r in resultats["results"]])
    tests = res[res["type"] == "test"]
    n_ok = (res["statut"].isin(["pass", "success"])).sum()
    q = st.columns(3)
    q[0].metric("Étapes réussies du dernier dbt build", f"{n_ok} / {len(res)}", border=True)
    q[1].metric("Tests de données", f"{(tests['statut'] == 'pass').sum()} PASS", f"sur {len(tests)}",
                delta_color="off", border=True)
    q[2].metric("Dernier build (UTC)", resultats["metadata"]["generated_at"][:16].replace("T", " "),
                border=True)
st.markdown("Tests utilisés : `unique` et `not_null` sur chaque clé, `not_null` sur les colonnes clés, "
            "`accepted_values` sur les colonnes catégorielles, et un test maison `not_empty` (macro) "
            "qui échoue si une table est vide. En amont, `bronze_to_silver.py` retire les doublons, puis "
            "vérifie que les phases sont connues, que chaque partie a tous ses tours, que les coups valent C ou D, "
            "que les gains suivent la matrice et que les scores cumulés sont cohérents.")
capture("dbt_build.png", "Sortie de dbt build dans le terminal : tout est vert")

# ---------------------------------------------------------------------------
# 6. Choix d'architecture
# ---------------------------------------------------------------------------
st.header("6. Choix d'architecture")
CHOIX = [
    ("Architecture médaillon",
     "Séparer brut, propre et analytique. Le bronze n'est jamais modifié : on peut tout reconstruire "
     "à partir de lui, et une erreur de transformation ne détruit aucune donnée."),
    ("OBT en silver",
     "Une seule table dénormalisée au grain « coup d'un joueur ». Le volume est faible et Parquet et DuckDB "
     "stockent en colonnes (la redondance se compresse) : les marts lisent une table, sans jointure."),
    ("Parquet",
     "Format en colonnes, typé et compressé : les types sont conservés entre silver et gold, "
     "contrairement au CSV."),
    ("DuckDB",
     "Base analytique embarquée dans un fichier, sans serveur : rapide sur des agrégations, "
     "lit directement le Parquet."),
    ("dbt",
     "Transformations SQL versionnées, dépendances déclarées (ref, source) donc lineage automatique, "
     "tests de qualité intégrés, macros Jinja pour ne pas répéter le code (make_key)."),
    ("Prompts versionnés",
     "Un prompt n'est jamais modifié : chaque changement crée une version (v1, v2). Chaque ligne stocke "
     "prompt_id et le texte exact, ce qui permet de comparer les versions."),
    ("Température 0 et réponse contrainte",
     "Le modèle répond C ou D sur la première ligne, lue par un parseur tolérant. Pas de texte libre "
     "à interpréter, et le taux de format respecté devient un indicateur mesuré."),
    ("Reproductibilité",
     "Tout aléa passe par une graine déterministe et les identifiants sont des MD5 tronqués de champs "
     "connus : relancer le pipeline donne les mêmes données."),
    ("Script reprenable",
     "Les scripts des parties avec le LLM (run_llm.py, run_ai_vs_ai.py) ignorent les parties déjà présentes "
     "et écrivent chaque partie une fois terminée, avec flush() : un run interrompu reprend où il s'était "
     "arrêté, sans rien écraser ni laisser de partie incomplète."),
]
for titre, pourquoi in CHOIX:
    with st.expander(titre):
        st.markdown(pourquoi)
