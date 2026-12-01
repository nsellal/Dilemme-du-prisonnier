"""Tableau de bord : le dilemme du prisonnier, stratégies codées contre IA.

Un onglet par mart dbt (une question métier). Chaque graphique est présenté dans
une carte : titre, description, graphique, analyse et conclusion calculées,
source et filtres appliqués.
"""

import sys
from pathlib import Path

import duckdb
import pandas as pd
import plotly.express as px
import streamlit as st

# Le script est dans dashboard/ : on ajoute src/ au chemin d'import pour lire config.py
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
from config import WAREHOUSE_PATH

st.set_page_config(page_title="Dilemme du prisonnier", layout="wide")

# ---------------------------------------------------------------------------
# Référentiels
# ---------------------------------------------------------------------------
NOMS_STRATEGIES = {"always_cooperate": "Always cooperate", "always_defect": "Always defect",
                   "tit_for_tat": "Tit for tat", "grim_trigger": "Grim trigger",
                   "random": "Random", "pavlov": "Pavlov", "tit_for_two_tats": "Tit for two tats"}
NOMS_PROFILS = {"neutre": "Neutre", "empathique": "Empathique", "calculateur": "Calculateur",
                "rancunier": "Rancunier", "vengeur": "Vengeur", "imitation": "Imitation"}

# Familles de stratégies (classification d'Axelrod)
GENTILLES = ["always_cooperate", "tit_for_tat", "grim_trigger", "pavlov", "tit_for_two_tats"]
RIPOSTENT = ["tit_for_tat", "grim_trigger", "tit_for_two_tats", "pavlov"]
GROUPES = {"Toutes les stratégies": list(NOMS_STRATEGIES),
           "Gentilles (ne trahissent jamais en premier)": GENTILLES,
           "Qui ripostent à une trahison": RIPOSTENT,
           "Qui trahissent en premier": ["always_defect", "random"]}
BASELINE = "always_defect"

# Palette sobre, validée (daltonisme, contraste) ; la couleur suit l'entité, jamais le rang
COULEURS_PROFILS = {"neutre": "#2F64A8", "empathique": "#D0643F", "calculateur": "#1F9A80",
                    "rancunier": "#A8791A", "vengeur": "#8A63C0", "imitation": "#C9497A"}
# Version 2 d'un profil : même teinte, plus foncée (validée contre la v1)
COULEURS_V2 = {"rancunier": "#7E4800", "vengeur": "#5631A6", "imitation": "#8A2450"}
COULEURS_VERSIONS = {"v1": "#9DB4CF", "v2": "#1F3A5F"}
COULEURS_TYPE = {"Stratégie codée": "#2F64A8", "Profil IA": "#D0643F"}
COULEURS_FAMILLE = {"Gentille": "#2F64A8", "Trahit en premier": "#D0643F"}
COULEURS_ISSUES = {"C/C coopération mutuelle": "#1F3A5F", "C/D exploité": "#9DB4CF",
                   "D/C exploite": "#E0A458", "D/D équilibre de Nash": "#B5523B"}
# Échelle divergente des cartes de chaleur : rouge (sous la moyenne) / gris / marine
DIVERGENTE = [[0, "#B5523B"], [0.5, "#EEEEEE"], [1, "#1F3A5F"]]
GRIS_REF = "#7A8793"
LIBELLES_TYPE = {"strategy": "Stratégie codée", "llm": "Profil IA"}

st.markdown("""
<style>
.block-container {padding-top: 1.5rem; max-width: 1500px;}
h1 {font-size: 1.55rem !important; font-weight: 600 !important; color: #1F3A5F;}
h3 {font-size: 1.15rem !important; font-weight: 600 !important;}
h5 {font-size: 1rem !important; font-weight: 600 !important; color: #1F3A5F;}
[data-testid="stMetricValue"] {font-size: 1.35rem;}
[data-testid="stSidebar"] h2 {font-size: 1.1rem;}
[data-testid="stSidebar"] h3 {font-size: 0.85rem !important; text-transform: uppercase;
                              letter-spacing: 0.04em; color: #5A6575;}
</style>
""", unsafe_allow_html=True)


# ---------------------------------------------------------------------------
# Fonctions utilitaires
# ---------------------------------------------------------------------------
def libelle(nom):
    """Nom lisible : 'grim_trigger' -> 'Grim trigger', 'empathique_v1' -> 'Empathique v1'."""
    if nom in NOMS_STRATEGIES:
        return NOMS_STRATEGIES[nom]
    profil, _, version = nom.rpartition("_")
    if profil in NOMS_PROFILS:
        return f"{NOMS_PROFILS[profil]} {version}"
    return NOMS_PROFILS.get(nom, nom)


def nb(x, d=2):
    """Nombre au format français : 2.7 -> '2,70'."""
    return f"{x:.{d}f}".replace(".", ",")


def pct(x):
    """Taux au format français : 0.73 -> '73 %'."""
    return f"{x * 100:.0f} %"


def ordinal(n):
    """Rang abrégé : 1 -> '1er', 5 -> '5e'."""
    return "1er" if n == 1 else f"{n}e"


def liste(noms):
    """'A', 'A et B', 'A, B et C'."""
    noms = list(noms)
    return noms[0] if len(noms) == 1 else ", ".join(noms[:-1]) + " et " + noms[-1]


def couleurs_prompts(prompt_ids):
    """Couleur de chaque prompt : teinte de son profil, plus foncée à partir de la v2."""
    couleurs = {}
    for p in prompt_ids:
        profil, _, version = p.rpartition("_")
        fonce = version != "v1" and profil in COULEURS_V2
        couleurs[libelle(p)] = COULEURS_V2[profil] if fonce else COULEURS_PROFILS[profil]
    return couleurs


@st.cache_data
def requete(sql, params=None):
    """Exécute une requête paramétrée sur la base gold (lecture seule, mise en cache)."""
    with duckdb.connect(str(WAREHOUSE_PATH), read_only=True) as con:
        return con.execute(sql, params or []).df()


def marqueurs(valeurs):
    """Marqueurs '?, ?, ?' pour une clause IN paramétrée."""
    return ", ".join("?" for _ in valeurs)


def styliser(fig, hauteur=420):
    """Style commun, sobre : fond blanc, grille discrète, légende horizontale en haut."""
    fig.update_layout(height=hauteur, plot_bgcolor="white", paper_bgcolor="white",
                      font=dict(color="#1A1F2B", size=12), margin=dict(t=40, b=10, l=10, r=10),
                      legend=dict(orientation="h", yanchor="bottom", y=1.02, x=0, title_text=""),
                      hoverlabel=dict(bgcolor="white"))
    fig.update_xaxes(gridcolor="#E6E8EB", zeroline=False, linecolor="#C9CED6")
    fig.update_yaxes(gridcolor="#E6E8EB", zeroline=False, linecolor="#C9CED6")
    return fig


def carte(titre, description, fig, analyse, conclusion, source, filtres, donnees=None):
    """Présente un graphique : titre, description, graphique, analyse, conclusion, source."""
    with st.container(border=True):
        st.markdown(f"##### {titre}")
        st.caption(description)
        st.plotly_chart(fig, width="stretch")
        col_a, col_c = st.columns([3, 2], gap="large")
        with col_a:
            st.markdown("**Analyse**")
            st.markdown("\n".join(f"- {ligne}" for ligne in analyse))
        with col_c:
            st.markdown("**Conclusion**")
            st.markdown(conclusion)
        st.caption(f"Source : `{source}` · Filtres appliqués : {filtres}")
        if afficher_tables and donnees is not None:
            st.dataframe(donnees.round(3), width="stretch", hide_index=True)


def en_tete(question, contexte):
    """En-tête d'un onglet : la question métier et son contexte."""
    st.subheader(question)
    st.caption(contexte)


# ---------------------------------------------------------------------------
# Données
# ---------------------------------------------------------------------------
classement = requete("select * from marts.mart_strategy_ranking")
evaluation = requete("select * from marts.mart_prompt_evaluation")
pvs_tous = requete("select * from marts.mart_profile_vs_strategy")
dyn_tous = requete("select * from marts.mart_round_dynamics")
comp_tous = requete("select * from marts.mart_ai_vs_coded")
issues_tous = requete("select * from marts.mart_outcomes")
ai_vs_ai = requete("select * from marts.mart_ai_vs_ai")

# ---------------------------------------------------------------------------
# Barre latérale : filtres
# ---------------------------------------------------------------------------
sb = st.sidebar
sb.header("Filtres")
sb.caption("Chaque graphique indique, sous son analyse, les filtres qui s'y appliquent.")

sb.subheader("Expérience")
modele = sb.selectbox("Modèle", sorted(evaluation["model"].unique()),
                      help="Modèle local interrogé via LM Studio.")
versions_dispo = sorted(evaluation["prompt_version"].unique())
versions = sb.multiselect("Versions de prompt", versions_dispo, default=versions_dispo,
                          help="Un prompt n'est jamais modifié : chaque changement crée une version.")

sb.subheader("Joueurs")
profils = sb.multiselect("Profils IA", list(NOMS_PROFILS), default=list(NOMS_PROFILS),
                         format_func=NOMS_PROFILS.get)
groupe = sb.selectbox("Présélection des adversaires", list(GROUPES))
# La clé dépend du groupe : changer de présélection réinitialise la liste
adversaires = sb.multiselect("Stratégies adverses", list(NOMS_STRATEGIES), default=GROUPES[groupe],
                             format_func=NOMS_STRATEGIES.get, key=f"adv_{groupe}")

sb.subheader("Stratégies codées")
contexte = sb.radio("Observer les stratégies codées", ["Entre elles (phase A)", "Face à l'IA (phase B)"],
                    help="S'applique aux onglets « Au fil des tours » et « Équilibre de Nash ».")
phase_code = "A" if contexte.startswith("Entre") else "B"

sb.subheader("Horizon")
tours = sb.slider("Plage de tours", 1, 200, (1, 50),
                  help="Les parties contre l'IA durent 50 tours, celles entre stratégies 200.")

sb.subheader("Affichage")
INDICATEURS_PVS = {"avg_payoff_per_round": "Gain de l'IA par tour",
                   "avg_opponent_payoff_per_round": "Gain de l'adversaire par tour",
                   "cooperation_rate": "Taux de coopération de l'IA",
                   "mutual_cooperation_rate": "Taux de coopération mutuelle",
                   "fidelity_rate": "Fidélité à la stratégie cible"}
indic_pvs = sb.selectbox("Indicateur de la carte profil × adversaire", list(INDICATEURS_PVS),
                         format_func=INDICATEURS_PVS.get)
INDICATEURS_DYN = {"cooperation_rate": "Taux de coopération", "avg_payoff": "Gain moyen par tour"}
indic_dyn = sb.selectbox("Indicateur au fil des tours", list(INDICATEURS_DYN), format_func=INDICATEURS_DYN.get)
afficher_baseline = sb.checkbox("Afficher la baseline Always defect", value=True)
afficher_tables = sb.checkbox("Afficher les tables de données", value=False)

# Prompts retenus par les filtres : sert de clé de filtrage pour tous les marts
evaluation_f = evaluation[(evaluation["model"] == modele) & evaluation["profile"].isin(profils)
                          & evaluation["prompt_version"].isin(versions)].copy()
prompts = evaluation_f["prompt_id"].tolist()
evaluation_f["Prompt"] = evaluation_f["prompt_id"].map(libelle)

if not prompts or not adversaires:
    st.warning("Sélectionnez au moins un profil IA, une version de prompt et une stratégie adverse.")
    st.stop()

n_coups = requete("select count(*) as n from intermediate.int_moves")["n"].iloc[0]
sb.divider()
sb.caption(f"Base : `gold/warehouse.duckdb` · {n_coups:,} coups".replace(",", " "))

TXT_IA = f"modèle, versions, profils ({len(prompts)} prompt(s))"
TXT_ADV = f"adversaires ({len(adversaires)})"

# ---------------------------------------------------------------------------
# En-tête et indicateurs clés
# ---------------------------------------------------------------------------
st.title("Dilemme du prisonnier : stratégies codées contre IA")
st.markdown("Quel est l'impact de l'IA, et que peut-on en déduire par rapport aux stratégies codées ?")
st.caption(f"Tournoi façon Axelrod (1981) · 7 stratégies codées (200 tours) · 6 profils IA ({modele}, "
           "50 tours) face au code puis entre eux · gains C/C = 3, D/C = 5, C/D = 0, D/D = 1.")

n_parties = requete("select count(distinct game_id) as n from intermediate.int_moves "
                    "where phase = 'A' or model = ?", [modele])["n"].iloc[0]
meilleure_strat = classement.sort_values("ranking").iloc[0]
meilleur_profil = evaluation_f.sort_values("avg_payoff_per_round", ascending=False).iloc[0]
format_global = (evaluation_f["format_rate"] * evaluation_f["n_moves"]).sum() / evaluation_f["n_moves"].sum()
# Baseline : Always defect sur les 50 premiers tours face aux 7 stratégies (même horizon que l'IA)
baseline = comp_tous.loc[comp_tous["player"] == BASELINE, "avg_payoff_per_round"].mean()

k = st.columns(5)
k[0].metric("Parties jouées", int(n_parties), border=True)
k[1].metric("Format de réponse respecté", pct(format_global), border=True)
k[2].metric("Baseline Always defect", f"{nb(baseline)} pts/tour", "50 premiers tours",
            delta_color="off", border=True)
k[3].metric("Meilleure stratégie codée", libelle(meilleure_strat["strategy"]),
            f"{nb(meilleure_strat['avg_payoff_per_round'])} pts/tour sur 200 tours", delta_color="off", border=True)
k[4].metric("Meilleur profil IA", meilleur_profil["Prompt"],
            f"{meilleur_profil['avg_payoff_per_round'] - baseline:+.2f} pts/tour vs baseline".replace(".", ","),
            border=True)

onglets = st.tabs(["Tournoi des stratégies", "Évaluation des prompts", "Profil × adversaire",
                   "Au fil des tours", "IA contre code", "Équilibre de Nash", "IA contre IA",
                   "Rejouer une partie"])

# ---------------------------------------------------------------------------
# Onglet 1 : mart_strategy_ranking
# ---------------------------------------------------------------------------
with onglets[0]:
    en_tete("Quelle stratégie codée gagne le tournoi ?",
            "Phase A : chaque stratégie affronte les 6 autres et elle-même, 200 tours par partie. "
            "Cet onglet sert de référence avant d'introduire l'IA.")
    cl = classement.sort_values("ranking").copy()
    cl["Stratégie"] = cl["strategy"].map(libelle)
    cl["Famille"] = cl["strategy"].map(lambda s: "Gentille" if s in GENTILLES else "Trahit en premier")
    n_tete = 0
    for s in cl["strategy"]:
        if s not in GENTILLES:
            break
        n_tete += 1
    premier, second, dernier = cl.iloc[0], cl.iloc[1], cl.iloc[-1]
    rang_ad = int(cl.loc[cl["strategy"] == BASELINE, "ranking"].iloc[0])

    fig = px.bar(cl.sort_values("avg_payoff_per_round"), x="avg_payoff_per_round", y="Stratégie",
                 orientation="h", color="Famille", color_discrete_map=COULEURS_FAMILLE,
                 text_auto=".2f",
                 labels={"avg_payoff_per_round": "Gain moyen par tour (0 à 5)", "Stratégie": ""})
    fig.update_traces(textposition="outside", cliponaxis=False)
    carte("Classement des 7 stratégies codées",
          "Gain moyen par tour, sur l'ensemble des parties de la phase A. Couleur : famille de la stratégie "
          "(gentille = ne trahit jamais la première).",
          styliser(fig, 360),
          [f"{premier['Stratégie']} gagne avec {nb(premier['avg_payoff_per_round'])} pts/tour, "
           f"{nb(premier['avg_payoff_per_round'] - second['avg_payoff_per_round'])} devant {second['Stratégie']}.",
           f"Les {n_tete} premières places reviennent à des stratégies gentilles.",
           f"Always defect, qui trahit toujours, n'est que {ordinal(rang_ad)} ; {dernier['Stratégie']} ferme la marche "
           f"({nb(dernier['avg_payoff_per_round'])})."],
          "Le résultat d'Axelrod est retrouvé : ne pas trahir en premier tout en sachant riposter est la "
          "combinaison gagnante." if n_tete >= 4 else
          "Le résultat d'Axelrod n'est que partiellement retrouvé sur ce tournoi.",
          "marts.mart_strategy_ranking", "aucun (phase A complète)",
          cl.drop(columns=["strategy"]))

    corr = cl["cooperation_rate"].corr(cl["avg_payoff_per_round"])
    ac = cl[cl["strategy"] == "always_cooperate"].iloc[0]
    fig = px.scatter(cl, x="cooperation_rate", y="avg_payoff_per_round", color="Famille", text="Stratégie",
                     color_discrete_map=COULEURS_FAMILLE,
                     labels={"cooperation_rate": "Taux de coopération", "avg_payoff_per_round": "Gain moyen par tour"})
    fig.update_traces(marker=dict(size=12, line=dict(color="white", width=2)), textposition="top center")
    fig.update_xaxes(tickformat=".0%", range=[-0.05, 1.08])
    carte("Coopérer plus rapporte-t-il plus ?",
          "Chaque point est une stratégie : taux de coopération (horizontal) et gain moyen par tour (vertical).",
          styliser(fig, 380),
          [f"Corrélation entre coopération et gain : {nb(corr)}.",
           f"Always cooperate coopère à {pct(ac['cooperation_rate'])} mais n'est que {ordinal(int(ac['ranking']))} : "
           "elle se fait exploiter par les stratégies qui trahissent.",
           f"Le vainqueur, {premier['Stratégie']}, coopère à {pct(premier['cooperation_rate'])}."],
          "Coopérer est rentable, mais pas sans condition : le gain maximal est atteint par les stratégies "
          "qui coopèrent beaucoup tout en punissant la trahison.",
          "marts.mart_strategy_ranking", "aucun (phase A complète)")

# ---------------------------------------------------------------------------
# Onglet 2 : mart_prompt_evaluation
# ---------------------------------------------------------------------------
with onglets[1]:
    en_tete("Les profils IA suivent-ils leur prompt ?",
            "Évaluation des prompts sur trois critères : format de réponse respecté, fidélité à une stratégie "
            "cible, comportement observé (riposte, pardon, trahison sans provocation) et score obtenu.")
    premier_coup = requete(f"select prompt_id, avg(cooperated::int) as first_coop_rate "
                           f"from intermediate.int_moves where player_type = 'llm' and phase = 'B' and round = 1 "
                           f"and model = ? and prompt_id in ({marqueurs(prompts)}) group by prompt_id",
                           [modele, *prompts])
    ev = evaluation_f.merge(premier_coup, on="prompt_id", how="left", validate="one_to_one")

    indicateurs = {"first_coop_rate": "Coopère au tour 1", "retaliation_rate": "Riposte après une trahison",
                   "forgiveness_rate": "Pardonne après une trahison",
                   "unprovoked_defection_rate": "Trahit sans provocation"}
    long = ev.melt(id_vars=["Prompt"], value_vars=list(indicateurs), var_name="Indicateur", value_name="Taux")
    long["Indicateur"] = long["Indicateur"].map(indicateurs)
    fig = px.bar(long, x="Prompt", y="Taux", color="Indicateur", barmode="group",
                 color_discrete_sequence=["#2F64A8", "#D0643F", "#1F9A80", "#A8791A"], labels={"Prompt": ""})
    fig.update_traces(marker_line_color="white", marker_line_width=2)
    fig.update_yaxes(tickformat=".0%", range=[0, 1.05])
    traitres = ev.loc[ev["first_coop_rate"] == 0, "Prompt"].tolist()
    gratuit = ev.sort_values("unprovoked_defection_rate", ascending=False).iloc[0]
    pardon = ev.sort_values("forgiveness_rate", ascending=False).iloc[0]
    carte("Profil comportemental de chaque prompt",
          "Quatre taux par prompt. Riposte, pardon et trahison sans provocation sont conditionnels : "
          "calculés uniquement sur les tours où la situation s'est présentée.",
          styliser(fig),
          [f"{len(traitres)} prompt(s) sur {len(ev)} trahissent dès le tour 1 dans toutes leurs parties"
           + (f" : {liste(traitres)}." if traitres else "."),
           f"Trahison sans provocation la plus forte : {gratuit['Prompt']} ({pct(gratuit['unprovoked_defection_rate'])}).",
           f"Le prompt qui pardonne le plus est {pardon['Prompt']} ({pct(pardon['forgiveness_rate'])})."],
          "Le modèle penche vers la trahison : une consigne de personnalité « dure » se traduit par une "
          "trahison immédiate, avant même toute provocation." if traitres else
          "Tous les prompts commencent par coopérer au moins une fois.",
          "marts.mart_prompt_evaluation + intermediate.int_moves (tour 1)", TXT_IA,
          ev[["Prompt", *indicateurs]])

    avec_cible = ev.dropna(subset=["fidelity_rate"])
    if not avec_cible.empty:
        fig = px.bar(avec_cible.sort_values("fidelity_rate"), x="fidelity_rate", y="Prompt", orientation="h",
                     color="Prompt", color_discrete_map=couleurs_prompts(avec_cible["prompt_id"]), text_auto=".0%",
                     labels={"fidelity_rate": "Part des tours joués comme la stratégie cible", "Prompt": ""})
        fig.update_traces(textposition="outside", cliponaxis=False)
        fig.update_layout(showlegend=False)
        fig.update_xaxes(tickformat=".0%", range=[0, 1.05])
        max_fid = avec_cible["fidelity_rate"].max()
        carte("Fidélité à la stratégie cible",
              "Part des tours où le LLM joue le même coup que sa stratégie cible face au même historique. "
              "Cibles : Rancunier → Grim trigger, Imitation → Tit for tat, Vengeur → vengeur codé.",
              styliser(fig, 300),
              [f"{r['Prompt']} : {pct(r['fidelity_rate'])} des tours conformes." for _, r in avec_cible.iterrows()]
              + [f"Format de réponse respecté : {pct(format_global)}."],
              "Le modèle respecte parfaitement le format, mais aucun prompt ne reproduit fidèlement sa "
              "stratégie cible : la consigne est comprise dans l'esprit, pas appliquée à la lettre."
              if max_fid < 0.9 else "Au moins un prompt reproduit fidèlement sa stratégie cible.",
              "marts.mart_prompt_evaluation", TXT_IA)

    # Comparaison des versions : fidélité séparée selon le coup qu'aurait joué la cible
    fid = requete(f"""
        select prompt_id, profile, prompt_version, target_move,
               avg(matches_target::int) as fidelity_rate, count(*) as n_moves
        from intermediate.int_moves
        where player_type = 'llm' and phase = 'B' and model = ? and target_move is not null
          and prompt_id in ({marqueurs(prompts)})
        group by all""", [modele, *prompts])
    n_versions = ev.groupby("profile")["prompt_version"].nunique()
    profils_multi = n_versions[n_versions > 1].index.tolist()
    if profils_multi:
        f2 = fid[fid["profile"].isin(profils_multi)].copy()
        f2["Profil"] = f2["profile"].map(NOMS_PROFILS)
        attendus = {"C": "Quand la cible coopère (C)", "D": "Quand la cible trahit (D)"}
        f2["Coup attendu"] = f2["target_move"].map(attendus)
        vs = sorted(f2["prompt_version"].unique())
        fig = px.bar(f2, x="Profil", y="fidelity_rate", color="prompt_version", barmode="group",
                     facet_col="Coup attendu", text_auto=".0%",
                     category_orders={"Coup attendu": list(attendus.values()), "prompt_version": vs},
                     color_discrete_map=COULEURS_VERSIONS,
                     labels={"fidelity_rate": "Fidélité à la cible", "Profil": "", "prompt_version": "Version"})
        fig.for_each_annotation(lambda a: a.update(text=a.text.split("=")[-1]))
        fig.update_traces(textposition="outside", cliponaxis=False, marker_line_color="white", marker_line_width=2)
        fig.update_yaxes(tickformat=".0%", range=[0, 1.12])

        v_old, v_new = vs[0], vs[-1]
        par_version = ev[ev["profile"].isin(profils_multi)].set_index(["profile", "prompt_version"])
        lignes = []
        gains = []
        for p in profils_multi:
            a, b = par_version.loc[(p, v_old)], par_version.loc[(p, v_new)]
            gains.append(b["avg_payoff_per_round"] - a["avg_payoff_per_round"])
            lignes.append(f"{NOMS_PROFILS[p]} : fidélité {pct(a['fidelity_rate'])} → {pct(b['fidelity_rate'])}, "
                          f"gain {nb(a['avg_payoff_per_round'])} → {nb(b['avg_payoff_per_round'])} pts/tour.")

        def fid_ponderee(version, coup):
            """Fidélité moyenne pondérée par le nombre de tours concernés."""
            d = f2[(f2["prompt_version"] == version) & (f2["target_move"] == coup)]
            return (d["fidelity_rate"] * d["n_moves"]).sum() / d["n_moves"].sum() if d["n_moves"].sum() else None

        fc, fd = fid_ponderee(v_new, "C"), fid_ponderee(v_new, "D")
        if fc is not None and fd is not None:
            lignes.append(f"En {v_new}, fidélité de {pct(fc)} quand la cible coopère, mais de {pct(fd)} "
                          "quand elle trahit.")
        gain_moyen = sum(gains) / len(gains)
        conclusion = (f"Même modèle, autre formulation : remplacer une personnalité décrite en mots par une règle "
                      f"de décision explicite change le gain de {gain_moyen:+.2f} pt/tour en moyenne. ".replace(".", ",", 1)
                      + ("Le modèle reste en revanche réticent à trahir, même quand la règle l'exige."
                         if fc is not None and fd is not None and fd < fc - 0.1 else ""))
        carte(f"{v_old} contre {v_new} : la formulation du prompt change-t-elle le comportement ?",
              "Fidélité à la stratégie cible, séparée selon le coup qu'aurait joué la cible face au même "
              f"historique. Profils présents dans plusieurs versions : {liste([NOMS_PROFILS[p] for p in profils_multi])}.",
              styliser(fig, 380), lignes, conclusion,
              "intermediate.int_moves + marts.mart_prompt_evaluation", TXT_IA,
              f2[["Profil", "prompt_version", "target_move", "n_moves", "fidelity_rate"]])

    fig = px.scatter(ev, x="cooperation_rate", y="avg_payoff_per_round", color="Prompt", text="Prompt",
                     color_discrete_map=couleurs_prompts(ev["prompt_id"]),
                     symbol="prompt_version", symbol_map={"v1": "circle", "v2": "diamond"},
                     labels={"cooperation_rate": "Taux de coopération", "avg_payoff_per_round": "Gain moyen par tour"})
    fig.update_traces(marker=dict(size=13, line=dict(color="white", width=2)), textposition="top center")
    fig.update_xaxes(tickformat=".0%", range=[-0.05, 1.05])
    if afficher_baseline:
        fig.add_hline(y=baseline, line_dash="dash", line_color=GRIS_REF,
                      annotation_text="Baseline Always defect", annotation_position="bottom right")
    au_dessus = ev[ev["avg_payoff_per_round"] > baseline]
    carte("Score obtenu selon le niveau de coopération",
          "Chaque point est un prompt : taux de coopération et gain moyen par tour sur ses 7 parties.",
          styliser(fig, 380).update_layout(showlegend=False),
          [f"{len(au_dessus)} prompt(s) sur {len(ev)} dépassent la baseline Always defect ({nb(baseline)})"
           + (f" : {liste(au_dessus['Prompt'])}." if len(au_dessus) else "."),
           f"Meilleur score : {meilleur_profil['Prompt']} ({nb(meilleur_profil['avg_payoff_per_round'])} pts/tour, "
           f"{pct(meilleur_profil['cooperation_rate'])} de coopération).",
           f"Temps de réponse médian : de {nb(ev['median_response_time'].min())} à "
           f"{nb(ev['median_response_time'].max())} s selon le prompt."],
          (f"Plus un prompt coopère, plus il marque (corrélation de {nb(ev['cooperation_rate'].corr(ev['avg_payoff_per_round']))}) : "
           "chez l'IA comme chez les stratégies codées, la coopération paie, et les prompts qui trahissent "
           "restent au niveau de la baseline.") if len(ev) > 2 else "Sélectionnez plus de prompts pour comparer.",
          "marts.mart_prompt_evaluation", TXT_IA,
          ev[["Prompt", "format_rate", "fidelity_rate", "avg_payoff_per_round", "cooperation_rate",
              "median_response_time"]])

# ---------------------------------------------------------------------------
# Onglet 3 : mart_profile_vs_strategy
# ---------------------------------------------------------------------------
with onglets[2]:
    en_tete("Comment chaque profil IA s'en sort-il face à chaque stratégie ?",
            "Phase B : chaque prompt affronte chaque stratégie codée pendant 50 tours. "
            "L'indicateur de la carte de chaleur se choisit dans la barre latérale.")
    pvs = pvs_tous[(pvs_tous["model"] == modele) & pvs_tous["prompt_id"].isin(prompts)
                   & pvs_tous["opponent"].isin(adversaires)].copy()
    if pvs.empty:
        st.warning("Aucune donnée pour cette sélection.")
    else:
        pvs["Prompt"] = pvs["prompt_id"].map(libelle)
        pvs["Adversaire"] = pvs["opponent"].map(libelle)
        nom_ind = INDICATEURS_PVS[indic_pvs]
        valeurs = pvs.dropna(subset=[indic_pvs])
        if valeurs.empty:
            st.info(f"« {nom_ind} » n'est défini pour aucun prompt sélectionné (pas de stratégie cible).")
        else:
            grille = valeurs.pivot(index="Prompt", columns="Adversaire", values=indic_pvs)
            moyenne = valeurs[indic_pvs].mean()
            est_taux = indic_pvs not in ("avg_payoff_per_round", "avg_opponent_payoff_per_round")
            fmt = pct if est_taux else nb
            fig = px.imshow(grille, text_auto=".0%" if est_taux else ".2f", aspect="auto",
                            color_continuous_scale=DIVERGENTE, color_continuous_midpoint=moyenne,
                            labels={"x": "", "y": "", "color": ""})
            fig.update_xaxes(side="top")
            haut = valeurs.loc[valeurs[indic_pvs].idxmax()]
            bas = valeurs.loc[valeurs[indic_pvs].idxmin()]
            par_prompt = valeurs.groupby("Prompt")[indic_pvs].mean().sort_values()
            carte(f"{nom_ind}, par prompt et par adversaire",
                  "Carte de chaleur centrée sur la moyenne : marine au-dessus, rouge en dessous, gris autour.",
                  styliser(fig, 380),
                  [f"Moyenne de la sélection : {fmt(moyenne)}.",
                   f"Case la plus haute : {haut['Prompt']} contre {haut['Adversaire']} ({fmt(haut[indic_pvs])}).",
                   f"Case la plus basse : {bas['Prompt']} contre {bas['Adversaire']} ({fmt(bas[indic_pvs])}).",
                   f"En moyenne sur les adversaires, {par_prompt.index[-1]} est en tête ({fmt(par_prompt.iloc[-1])}) "
                   f"et {par_prompt.index[0]} en dernier ({fmt(par_prompt.iloc[0])})."],
                  f"L'écart entre prompts ({fmt(par_prompt.iloc[-1] - par_prompt.iloc[0])}) montre que la "
                  "personnalité donnée par le prompt pèse davantage que l'adversaire rencontré."
                  if len(par_prompt) > 1 else "Sélectionnez plusieurs prompts pour comparer.",
                  "marts.mart_profile_vs_strategy", f"{TXT_IA}, {TXT_ADV}, indicateur",
                  pvs.drop(columns=["matchup_key"]))

        fig = px.scatter(pvs, x="avg_opponent_payoff_per_round", y="avg_payoff_per_round", color="Prompt",
                         symbol="Adversaire", color_discrete_map=couleurs_prompts(pvs["prompt_id"]),
                         labels={"avg_opponent_payoff_per_round": "Gain de l'adversaire par tour",
                                 "avg_payoff_per_round": "Gain de l'IA par tour"})
        fig.update_traces(marker=dict(size=11, line=dict(color="white", width=1.5)))
        fig.add_shape(type="line", x0=0, y0=0, x1=5, y1=5, line=dict(color=GRIS_REF, dash="dot"))
        fig.update_xaxes(range=[-0.2, 5.2])
        fig.update_yaxes(range=[-0.2, 5.2])
        gagne = (pvs["avg_payoff_per_round"] >= pvs["avg_opponent_payoff_per_round"]).mean()
        mutuel = pvs[(pvs["avg_payoff_per_round"] >= 2.9) & (pvs["avg_opponent_payoff_per_round"] >= 2.9)]
        carte("Qui gagne le duel : l'IA ou son adversaire ?",
              "Chaque point est une partie. Au-dessus de la diagonale, l'IA marque plus que son adversaire ; "
              "le coin en haut à droite (3, 3) correspond à la coopération mutuelle.",
              styliser(fig, 460),
              [f"L'IA marque au moins autant que son adversaire dans {pct(gagne)} des parties.",
               f"{len(mutuel)} partie(s) sur {len(pvs)} atteignent la coopération mutuelle (≈ 3 pts chacun)"
               + (f", dont {mutuel['Prompt'].value_counts().index[0]} le plus souvent." if len(mutuel) else "."),
               f"{(pvs['avg_opponent_payoff_per_round'] < 0.5).sum()} partie(s) où l'adversaire marque moins de "
               "0,5 pt/tour : l'IA l'exploite."],
              "Paradoxe d'Axelrod : un joueur qui trahit ne perd presque jamais son duel, mais il perd le tournoi, "
              "car il s'interdit les 3 points par tour de la coopération mutuelle.",
              "marts.mart_profile_vs_strategy", f"{TXT_IA}, {TXT_ADV}")

# ---------------------------------------------------------------------------
# Onglet 4 : mart_round_dynamics
# ---------------------------------------------------------------------------
with onglets[3]:
    en_tete("Comment le comportement évolue-t-il au fil des tours ?",
            "Moyenne, tour par tour, sur tous les adversaires de chaque joueur (le mart est agrégé par joueur : "
            "le filtre adversaires ne s'y applique pas). Référence en pointillés : Tit for tat.")
    nom_dyn = INDICATEURS_DYN[indic_dyn]
    dyn = dyn_tous[(dyn_tous["player"].isin(prompts)) & (dyn_tous["model"] == modele)
                   & (dyn_tous["phase"] == "B") & dyn_tous["round"].between(*tours)].copy()
    ref = dyn_tous[(dyn_tous["player"] == "tit_for_tat") & (dyn_tous["phase"] == phase_code)
                   & dyn_tous["round"].between(*tours)]
    if dyn.empty:
        st.warning("Aucun tour joué par l'IA dans cette plage (les parties contre l'IA durent 50 tours).")
    else:
        dyn["Joueur"] = dyn["player"].map(libelle)
        fig = px.line(dyn, x="round", y=indic_dyn, color="Joueur",
                      color_discrete_map=couleurs_prompts(dyn["player"].unique()),
                      labels={"round": "Tour", indic_dyn: nom_dyn})
        fig.update_traces(line_width=2)
        fig.for_each_trace(lambda t: t.update(line_dash="dot") if not t.name.endswith("v1") else None)
        fig.add_scatter(x=ref["round"], y=ref[indic_dyn], name=f"Tit for tat ({contexte.split(' (')[0].lower()})",
                        mode="lines", line=dict(color=GRIS_REF, dash="dash", width=2))
        if indic_dyn == "cooperation_rate":
            fig.update_yaxes(tickformat=".0%", range=[0, 1.02])
        fig.update_layout(hovermode="x unified")

        # Stabilité : 10 premiers contre 10 derniers tours de la plage, pour chaque prompt
        dernier_tour = int(dyn["round"].max())
        debut = dyn[dyn["round"] < tours[0] + 10].groupby("Joueur")[indic_dyn].mean()
        fin = dyn[dyn["round"] > dernier_tour - 10].groupby("Joueur")[indic_dyn].mean()
        ecarts = (fin - debut)
        seuil = 0.05 if indic_dyn == "cooperation_rate" else 0.15
        fmt = pct if indic_dyn == "cooperation_rate" else nb
        txt_seuil = "5 points de coopération" if indic_dyn == "cooperation_rate" else f"{nb(seuil)} pt/tour"
        stables = ecarts[ecarts.abs() <= seuil]
        bouge = ecarts.abs().sort_values().index[-1]
        carte(f"{nom_dyn}, tour par tour",
              f"Tours {tours[0]} à {dernier_tour}. Une courbe par prompt.",
              styliser(fig, 440),
              [f"{len(stables)} prompt(s) sur {len(ecarts)} varient de moins de {txt_seuil} entre les 10 premiers "
               f"et les 10 derniers tours de la plage.",
               f"Plus forte évolution : {bouge} ({fmt(debut[bouge])} → {fmt(fin[bouge])}).",
               f"Tit for tat en référence : {fmt(ref[indic_dyn].mean())} en moyenne sur la plage."
               if not ref.empty else "Pas de référence Tit for tat sur cette plage."],
              "Le comportement de l'IA se fige en quelques tours : 50 tours suffisent pour l'observer."
              if len(stables) == len(ecarts) else
              f"La plupart des prompts se figent vite, mais {liste([j for j in ecarts.index if j not in stables.index])} "
              "évolue(nt) encore sur la plage choisie.",
              "marts.mart_round_dynamics", f"{TXT_IA}, plage de tours, contexte des stratégies codées",
              dyn[["Joueur", "round", "n_moves", "cooperation_rate", "avg_payoff"]])

        seg = dyn.assign(Période=dyn["round"].map(
            lambda r: "10 premiers tours" if r < tours[0] + 10 else
            ("10 derniers tours" if r > dernier_tour - 10 else "Milieu de partie")))
        seg = seg.groupby(["Joueur", "Période"], as_index=False)[indic_dyn].mean()
        fig = px.bar(seg, x="Joueur", y=indic_dyn, color="Période", barmode="group",
                     category_orders={"Période": ["10 premiers tours", "Milieu de partie", "10 derniers tours"]},
                     color_discrete_sequence=["#9DB4CF", "#4F7CAC", "#1F3A5F"],
                     labels={"Joueur": "", indic_dyn: nom_dyn})
        fig.update_traces(marker_line_color="white", marker_line_width=2)
        if indic_dyn == "cooperation_rate":
            fig.update_yaxes(tickformat=".0%", range=[0, 1.02])
        baisse = ecarts[ecarts < -seuil]
        carte("Début, milieu et fin de partie",
              "Même indicateur, moyenné sur trois périodes de la plage de tours, pour lire la tendance d'un coup d'œil.",
              styliser(fig, 340),
              [f"{len(baisse)} prompt(s) baissent nettement entre le début et la fin"
               + (f" : {liste(baisse.index)}." if len(baisse) else "."),
               "Le nombre de tours n'est jamais annoncé au modèle : une baisse finale ne peut pas venir "
               "d'un effet de fin de partie anticipé."],
              "Les écarts se jouent dans les premiers tours : c'est l'ouverture (coopérer ou trahir d'emblée) "
              "qui fixe la suite de la partie.",
              "marts.mart_round_dynamics", f"{TXT_IA}, plage de tours")

# ---------------------------------------------------------------------------
# Onglet 5 : mart_ai_vs_coded
# ---------------------------------------------------------------------------
with onglets[4]:
    en_tete("L'IA fait-elle mieux que les stratégies codées ?",
            "Classement commun : tous les joueurs face aux mêmes adversaires, sur les 50 premiers tours de chaque "
            "partie (même horizon pour les stratégies codées et pour l'IA).")
    comp = comp_tous[comp_tous["opponent"].isin(adversaires)
                     & ((comp_tous["player_type"] == "strategy")
                        | ((comp_tous["model"] == modele) & comp_tous["player"].isin(prompts)))].copy()
    comp["Joueur"] = comp["player"].map(libelle)
    comp["Adversaire"] = comp["opponent"].map(libelle)
    comp["Type"] = comp["player_type"].map(LIBELLES_TYPE)
    synthese = comp.groupby(["Joueur", "player", "Type"], as_index=False)[
        ["avg_payoff_per_round", "cooperation_rate"]].mean()
    synthese["rang"] = synthese["avg_payoff_per_round"].rank(ascending=False, method="min").astype(int)
    synthese = synthese.sort_values("avg_payoff_per_round")
    ia = synthese[synthese["Type"] == "Profil IA"]
    code = synthese[synthese["Type"] == "Stratégie codée"]
    base = synthese.loc[synthese["player"] == BASELINE, "avg_payoff_per_round"].iloc[0]
    top_ia, top_code = ia.iloc[-1], code.iloc[-1]
    sous = ia[ia["avg_payoff_per_round"] < base]

    fig = px.bar(synthese, x="avg_payoff_per_round", y="Joueur", orientation="h", color="Type",
                 color_discrete_map=COULEURS_TYPE, text_auto=".2f",
                 labels={"avg_payoff_per_round": "Gain moyen par tour (50 premiers tours)", "Joueur": ""})
    fig.update_traces(textposition="outside", cliponaxis=False)
    if afficher_baseline:
        fig.add_vline(x=base, line_dash="dash", line_color=GRIS_REF,
                      annotation_text="Baseline Always defect", annotation_position="top")
    carte("Classement commun : stratégies codées et profils IA",
          "Gain moyen par tour face aux adversaires sélectionnés. Couleur : type de joueur.",
          styliser(fig, 480),
          [f"Meilleur profil IA : {top_ia['Joueur']} ({nb(top_ia['avg_payoff_per_round'])}), rang {top_ia['rang']} "
           f"sur {len(synthese)}.",
           f"Meilleure stratégie codée : {top_code['Joueur']} ({nb(top_code['avg_payoff_per_round'])}).",
           f"{len(sous)} profil(s) IA sur {len(ia)} font moins bien que la baseline Always defect ({nb(base)})."],
          f"L'IA n'invente pas de meilleure stratégie que le code : au mieux, {top_ia['Joueur']} rejoint les "
          "meilleures stratégies codées ; sans consigne coopérative, elle descend sous la baseline."
          if top_ia["avg_payoff_per_round"] <= top_code["avg_payoff_per_round"] + 0.05 else
          f"{top_ia['Joueur']} dépasse nettement toutes les stratégies codées sur cette sélection.",
          "marts.mart_ai_vs_coded", f"{TXT_IA}, {TXT_ADV}, baseline",
          synthese.drop(columns=["player"]))

    ordre = synthese.sort_values("avg_payoff_per_round", ascending=False)["Joueur"].tolist()
    grille = comp.pivot(index="Joueur", columns="Adversaire", values="avg_payoff_per_round").reindex(ordre)
    moyenne = comp["avg_payoff_per_round"].mean()
    fig = px.imshow(grille, text_auto=".2f", aspect="auto", color_continuous_scale=DIVERGENTE,
                    color_continuous_midpoint=moyenne, labels={"x": "", "y": "", "color": ""})
    fig.update_xaxes(side="top")
    meilleurs = comp.loc[comp.groupby("opponent")["avg_payoff_per_round"].idxmax()]
    ia_gagne = meilleurs[meilleurs["Type"] == "Profil IA"]
    lignes_ia = comp[comp["Type"] == "Profil IA"]
    vs_naif = lignes_ia.loc[lignes_ia["opponent"] == "always_cooperate", "avg_payoff_per_round"].max()
    vs_riposte = lignes_ia.loc[lignes_ia["opponent"].isin(RIPOSTENT), "avg_payoff_per_round"].median()
    carte("Détail par adversaire",
          "Gain moyen par tour de chaque joueur (lignes, triées par classement) contre chaque adversaire "
          "(colonnes). Carte centrée sur la moyenne.",
          styliser(fig, 520),
          [f"Moyenne générale : {nb(moyenne)} pts/tour.",
           f"Un profil IA obtient le meilleur score contre {len(ia_gagne)} adversaire(s) sur {len(meilleurs)}"
           + (f" ({liste(ia_gagne['Adversaire'])})." if len(ia_gagne) else "."),
           f"Contre Always cooperate, l'IA marque jusqu'à {nb(vs_naif)} pts/tour ; contre les stratégies "
           f"qui ripostent, sa médiane tombe à {nb(vs_riposte)}." if vs_naif == vs_naif and vs_riposte == vs_riposte
           else "Sélectionnez Always cooperate et une stratégie qui riposte pour comparer."],
          "La performance de l'IA dépend surtout de l'adversaire : elle exploite les naïfs et s'enlise face "
          "aux stratégies qui ripostent, ce qui la pénalise dans le classement global.",
          "marts.mart_ai_vs_coded", f"{TXT_IA}, {TXT_ADV}")

# ---------------------------------------------------------------------------
# Onglet 6 : mart_outcomes
# ---------------------------------------------------------------------------
with onglets[5]:
    en_tete("Qui reste coincé dans l'équilibre de Nash ?",
            "En un seul coup, trahir est toujours la meilleure réponse : D/D est l'équilibre de Nash. "
            "En jeu répété, la coopération mutuelle (C/C) rapporte plus. Part des tours de chaque joueur "
            "dans chacune des 4 issues.")
    issues_lib = {"cc_rate": "C/C coopération mutuelle", "cd_rate": "C/D exploité",
                  "dc_rate": "D/C exploite", "dd_rate": "D/D équilibre de Nash"}
    taux = list(issues_lib)

    def agreger_issues(df):
        """Fusionne les lignes d'un même joueur (versions adverses) : moyenne pondérée par le nombre de tours."""
        df = df.copy()
        for t in taux:
            df[t] = df[t] * df["n_moves"]
        g = df.groupby(["player", "player_type"], as_index=False)[taux + ["n_moves"]].sum()
        for t in taux:
            g[t] = g[t] / g["n_moves"]
        return g

    # Stratégies codées : en phase B, seulement face aux versions de prompt sélectionnées
    code_iss = issues_tous[(issues_tous["player_type"] == "strategy") & (issues_tous["phase"] == phase_code)
                           & ((issues_tous["phase"] == "A") | issues_tous["opponent_prompt_version"].isin(versions))]
    code_iss = agreger_issues(code_iss)
    ia_iss = issues_tous[(issues_tous["model"] == modele) & issues_tous["player"].isin(prompts)
                         & (issues_tous["phase"] == "B")]
    iss = pd.concat([code_iss, ia_iss[["player", "player_type", *taux, "n_moves"]]], ignore_index=True)
    iss["Joueur"] = iss["player"].map(libelle) + iss["player_type"].map({"strategy": " (codé)", "llm": " (IA)"})
    long = iss.melt(id_vars=["Joueur"], value_vars=taux, var_name="Issue", value_name="Part")
    long["Issue"] = long["Issue"].map(issues_lib)
    fig = px.bar(long, x="Part", y="Joueur", color="Issue", orientation="h",
                 category_orders={"Joueur": iss.sort_values("dd_rate")["Joueur"].tolist(),
                                  "Issue": list(issues_lib.values())},
                 color_discrete_map=COULEURS_ISSUES, labels={"Joueur": ""})
    fig.update_traces(marker_line_color="white", marker_line_width=2)
    fig.update_xaxes(tickformat=".0%")
    piege = ia_iss.loc[ia_iss["dd_rate"].idxmax()]
    contexte_txt = ("entre elles (phase A)" if phase_code == "A"
                    else f"face aux prompts {liste(versions)} (phase B)")
    carte("Répartition des issues par joueur",
          f"Stratégies codées observées {contexte_txt} ; profils IA en phase B. Triés par part de D/D.",
          styliser(fig, 560),
          [f"Profils IA : {pct(ia_iss['dd_rate'].mean())} des tours en D/D en moyenne, contre "
           f"{pct(code_iss['dd_rate'].mean())} pour les stratégies codées.",
           f"Le plus enlisé : {libelle(piege['player'])} ({pct(piege['dd_rate'])} en D/D).",
           f"Coopération mutuelle : {pct(ia_iss['cc_rate'].max())} au mieux pour l'IA, "
           f"{pct(code_iss['cc_rate'].max())} au mieux pour les stratégies codées."],
          "Laissée à elle-même, l'IA joue la logique du coup unique et s'installe dans l'équilibre de Nash ; "
          "une consigne coopérative ou une règle de décision explicite (prompts v2) l'en fait sortir.",
          "marts.mart_outcomes", f"{TXT_IA}, contexte des stratégies codées",
          iss.drop(columns=["player"]))

    # Stratégies codées : entre elles, puis face à chaque version de prompt sélectionnée
    cmp = issues_tous[(issues_tous["player_type"] == "strategy")
                      & ((issues_tous["phase"] == "A") | issues_tous["opponent_prompt_version"].isin(versions))].copy()
    cmp["Stratégie"] = cmp["player"].map(libelle)
    cmp["Contexte"] = cmp.apply(lambda r: "Entre elles (phase A)" if r["phase"] == "A"
                                else f"Face à l'IA {r['opponent_prompt_version']}", axis=1)
    contextes = ["Entre elles (phase A)"] + [f"Face à l'IA {v}" for v in sorted(versions)]
    fig = px.bar(cmp, x="Stratégie", y="dd_rate", color="Contexte", barmode="group",
                 category_orders={"Contexte": contextes},
                 color_discrete_map={"Entre elles (phase A)": "#C9CED6", "Face à l'IA v1": "#B5523B",
                                     "Face à l'IA v2": "#1F3A5F"},
                 labels={"dd_rate": "Part des tours en D/D", "Stratégie": ""})
    fig.update_traces(marker_line_color="white", marker_line_width=2)
    fig.update_yaxes(tickformat=".0%", range=[0, 1.02])
    piv = cmp.pivot(index="Stratégie", columns="Contexte", values="dd_rate")
    ref_a = piv["Entre elles (phase A)"]
    analyse = []
    for c in contextes[1:]:
        hausse = (piv[c] - ref_a).sort_values()
        analyse.append(f"{c} : D/D moyen de {pct(ref_a.mean())} → {pct(piv[c].mean())} ; "
                       f"{(piv[c] >= 0.5).sum()} stratégie(s) sur {len(piv)} au-dessus de 50 % ; "
                       f"plus forte variation : {hausse.index[-1]} ({hausse.iloc[-1] * 100:+.0f} points).")
    if {"Face à l'IA v1", "Face à l'IA v2"} <= set(piv.columns):
        dd_v1 = piv["Face à l'IA v1"].mean()
        dd_v2 = piv["Face à l'IA v2"].mean()
        conclusion = (f"Ce n'est pas l'IA en soi qui enlise la partie, mais la formulation de ses prompts : face aux "
                      f"v1, les stratégies codées passent {pct(dd_v1)} de leurs tours en D/D, "
                      f"face aux v2 seulement {pct(dd_v2)}.")
    else:
        conclusion = ("Sélectionnez les versions v1 et v2 dans la barre latérale pour comparer l'effet "
                      "de la formulation des prompts.")
    carte("L'IA entraîne-t-elle les stratégies codées dans l'équilibre de Nash ?",
          "Part des tours en D/D de chaque stratégie codée : entre elles, puis face aux profils IA de chaque "
          "version de prompt sélectionnée (tous modèles confondus pour la phase B).",
          styliser(fig, 380), analyse, conclusion,
          "marts.mart_outcomes", "versions de prompt",
          cmp[["Stratégie", "Contexte", "n_moves", "cc_rate", "dd_rate"]])

# ---------------------------------------------------------------------------
# Onglet 7 : mart_ai_vs_ai
# ---------------------------------------------------------------------------
with onglets[6]:
    en_tete("Comment les profils IA se comportent-ils entre eux ?",
            "Phase C : chaque prompt affronte chaque autre prompt et lui-même, 50 tours par partie. "
            "Le filtre des stratégies adverses ne s'applique pas ici.")
    # Les prompts retenus par les filtres, des deux côtés de la partie
    ava = ai_vs_ai[(ai_vs_ai["model"] == modele) & ai_vs_ai["prompt_id"].isin(prompts)
                   & ai_vs_ai["opponent"].isin(prompts)].copy()
    if ava.empty:
        st.warning("Aucune partie IA contre IA pour cette sélection.")
    else:
        ava["Prompt"] = ava["prompt_id"].map(libelle)
        ava["Adversaire"] = ava["opponent"].map(libelle)
        par_prompt = ava.groupby("Prompt")["avg_payoff_per_round"].mean().sort_values(ascending=False)
        ordre = par_prompt.index.tolist()
        grille = ava.pivot(index="Prompt", columns="Adversaire",
                           values="avg_payoff_per_round").reindex(index=ordre, columns=ordre)
        moyenne = ava["avg_payoff_per_round"].mean()
        fig = px.imshow(grille, text_auto=".2f", aspect="auto", color_continuous_scale=DIVERGENTE,
                        color_continuous_midpoint=moyenne, labels={"x": "", "y": "", "color": ""})
        fig.update_xaxes(side="top")

        # Partie miroir (un prompt contre lui-même) : coopère-t-il avec son double ?
        miroir = ava[ava["prompt_id"] == ava["opponent"]]
        bloc = miroir.loc[miroir["mutual_cooperation_rate"] >= 0.9, "prompt_id"].tolist()
        # Parties entre deux prompts différents : chaque paire apparaît deux fois (une vue par joueur)
        autres = ava[ava["prompt_id"] != ava["opponent"]]
        n_paires = len(autres) // 2
        n_paires_coop = int((autres["mutual_cooperation_rate"] >= 0.9).sum()) // 2
        # Paires mixtes : un prompt du bloc coopératif contre un prompt hors du bloc
        mixtes = autres[autres["prompt_id"].isin(bloc) & ~autres["opponent"].isin(bloc)]
        if len(bloc) >= 2 and not mixtes.empty:
            conclusion = (f"Les prompts qui coopèrent avec leur double forment un bloc : entre eux, la coopération "
                          f"mutuelle est atteinte. Face à un prompt hors du bloc, elle ne dépasse pas "
                          f"{pct(mixtes['mutual_cooperation_rate'].max())} des tours : entre deux IA, la coopération "
                          "n'émerge pas en cours de partie, elle doit être proposée dès l'ouverture.")
        else:
            conclusion = "Sélectionnez des prompts coopératifs et agressifs pour observer les blocs."
        carte("Gain par tour de chaque prompt face à chaque prompt adverse",
              "Lignes : le prompt observé ; colonnes : son adversaire, triés par gain moyen. La diagonale "
              "correspond aux parties d'un prompt contre lui-même. Carte centrée sur la moyenne.",
              styliser(fig, 520),
              [f"Moyenne de la sélection : {nb(moyenne)} pts/tour.",
               f"{len(bloc)} prompt(s) sur {len(miroir)} coopèrent avec leur double"
               + (f" : {liste([libelle(p) for p in bloc])}." if bloc else "."),
               f"{n_paires_coop} paire(s) de prompts différents sur {n_paires} atteignent la coopération "
               "mutuelle (au moins 90 % des tours en C/C).",
               f"En tête : {par_prompt.index[0]} ({nb(par_prompt.iloc[0])}) ; en dernier : "
               f"{par_prompt.index[-1]} ({nb(par_prompt.iloc[-1])})."],
              conclusion, "marts.mart_ai_vs_ai", TXT_IA, ava.drop(columns=["matchup_key"]))

        # Même prompt, deux terrains : face aux stratégies codées (phase B) et face à l'IA (phase C)
        COL_B, COL_C = "Face aux stratégies codées (phase B)", "Face aux profils IA (phase C)"
        terrains = ava.groupby("prompt_id", as_index=False)["avg_payoff_per_round"].mean()
        terrains = terrains.rename(columns={"avg_payoff_per_round": COL_C})
        terrains[COL_B] = terrains["prompt_id"].map(evaluation_f.set_index("prompt_id")["avg_payoff_per_round"])
        terrains["Prompt"] = terrains["prompt_id"].map(libelle)
        long = terrains.melt(id_vars=["Prompt"], value_vars=[COL_B, COL_C], var_name="Terrain", value_name="Gain")
        fig = px.bar(long, x="Prompt", y="Gain", color="Terrain", barmode="group", text_auto=".2f",
                     category_orders={"Prompt": ordre, "Terrain": [COL_B, COL_C]},
                     color_discrete_map={COL_B: "#9DB4CF", COL_C: "#1F3A5F"},
                     labels={"Prompt": "", "Gain": "Gain moyen par tour"})
        fig.update_traces(textposition="outside", cliponaxis=False, marker_line_color="white", marker_line_width=2)
        ecart = terrains[COL_C] - terrains[COL_B]
        # Corrélation des rangs (Spearman) : corrélation de Pearson calculée sur les rangs
        corr_rangs = terrains[COL_B].rank().corr(terrains[COL_C].rank())
        n_durs = len(miroir) - len(bloc)
        carte("Le même prompt face au code et face à l'IA",
              "Gain moyen par tour de chaque prompt : face aux 7 stratégies codées (phase B) et face aux profils "
              "IA sélectionnés (phase C).",
              styliser(fig, 380),
              [f"Gain moyen : {nb(terrains[COL_B].mean())} face au code, {nb(terrains[COL_C].mean())} face à l'IA "
               f"({ecart.mean():+.2f} pt/tour).".replace(".", ",", 1),
               f"Corrélation entre les deux classements : {nb(corr_rangs)}." if len(terrains) > 2
               else "Sélectionnez au moins 3 prompts pour comparer les classements.",
               f"{n_durs} prompt(s) sur {len(miroir)} ne coopèrent pas avec leur propre double."],
              (f"Le classement des prompts change peu, mais tous marquent moins face à l'IA : {n_durs} prompt(s) "
               f"sur {len(miroir)} n'y coopèrent même pas avec leur double, alors que {len(GENTILLES)} stratégies codées sur "
               f"{len(NOMS_STRATEGIES)} ne trahissent jamais en premier. Le terrain IA est plus hostile que le "
               "terrain codé.") if len(terrains) > 2 and corr_rangs > 0.8 and ecart.mean() < 0 else
              "Sur cette sélection, le classement des prompts n'est pas le même face au code et face à l'IA.",
              "marts.mart_ai_vs_ai + marts.mart_prompt_evaluation", TXT_IA,
              terrains[["Prompt", COL_B, COL_C]])

# ---------------------------------------------------------------------------
# Onglet 8 : intermediate.int_moves (exploration d'une partie)
# ---------------------------------------------------------------------------
with onglets[7]:
    en_tete("Que pense l'IA, tour par tour ?",
            "Exploration d'une partie de la phase B : coups, scores et justification écrite par le modèle "
            "à chaque tour (ligne 2 de sa réponse).")
    c1, c2 = st.columns(2)
    prompt_choisi = c1.selectbox("Profil IA", prompts, format_func=libelle)
    adversaire = c2.selectbox("Adversaire", adversaires, format_func=libelle)
    # Une ligne par tour : le coup de l'IA joint au coup de son adversaire (autre position)
    partie = requete("""
        select ia.round, ia.move, ia.opponent_move, ia.payoff, ia.score, adv.score as opponent_score,
               ia.justification, ia.response_time, ia.prompt_text
        from intermediate.int_moves ia
        join intermediate.int_moves adv
          on adv.game_id = ia.game_id and adv.round = ia.round and adv.position <> ia.position
        where ia.player_type = 'llm' and ia.model = ? and ia.prompt_id = ? and ia.opponent = ?
        order by ia.round""", [modele, prompt_choisi, adversaire])
    partie = partie[partie["round"].between(*tours)]
    if partie.empty:
        st.warning("Aucun tour pour cette sélection (les parties contre l'IA durent 50 tours).")
    else:
        nom_ia, nom_adv = libelle(prompt_choisi), libelle(adversaire)
        scores = partie.melt(id_vars=["round"], value_vars=["score", "opponent_score"],
                             var_name="Joueur", value_name="Score cumulé")
        scores["Joueur"] = scores["Joueur"].map({"score": nom_ia, "opponent_score": nom_adv})
        fig = px.line(scores, x="round", y="Score cumulé", color="Joueur",
                      color_discrete_map={nom_ia: COULEURS_TYPE["Profil IA"], nom_adv: COULEURS_TYPE["Stratégie codée"]},
                      labels={"round": "Tour"})
        fig.update_traces(line_width=2)
        fig.update_layout(hovermode="x unified")
        fin_p, t1 = partie.iloc[-1], partie.iloc[0]
        n_dd = ((partie["move"] == "D") & (partie["opponent_move"] == "D")).sum()
        vainqueur = nom_ia if fin_p["score"] > fin_p["opponent_score"] else (
            nom_adv if fin_p["score"] < fin_p["opponent_score"] else None)
        carte(f"{nom_ia} contre {nom_adv}",
              f"Scores cumulés des deux joueurs, tours {int(t1['round'])} à {int(fin_p['round'])}.",
              styliser(fig, 340),
              [f"Score au tour {int(fin_p['round'])} : {fin_p['score']} pour {nom_ia}, "
               f"{fin_p['opponent_score']} pour {nom_adv}.",
               f"L'IA coopère dans {pct((partie['move'] == 'C').mean())} des tours ; {n_dd} tour(s) en D/D.",
               f"Tour {int(t1['round'])} : l'IA joue {t1['move']} — « {t1['justification']} »"],
              (f"{vainqueur} remporte le duel" if vainqueur else "Égalité parfaite")
              + f", avec {nb(fin_p['score'] / int(fin_p['round']))} pts/tour pour l'IA "
                f"(3 = coopération mutuelle permanente).",
              "intermediate.int_moves", "modèle, profil et adversaire choisis, plage de tours")

        with st.container(border=True):
            st.markdown("##### Journal de la partie")
            st.caption("Coups, gains et justification du modèle à chaque tour.")
            tableau = partie.rename(columns={"round": "Tour", "move": "IA", "opponent_move": "Adversaire",
                                             "payoff": "Gain IA", "score": "Score IA",
                                             "opponent_score": "Score adversaire",
                                             "justification": "Justification de l'IA",
                                             "response_time": "Temps (s)"})
            st.dataframe(tableau.drop(columns=["prompt_text"]).round(2), width="stretch", hide_index=True,
                         height=380)
            with st.expander("Prompt système exact envoyé au modèle"):
                st.code(t1["prompt_text"], language=None)
