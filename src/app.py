"""Rapport interactif : le dilemme du prisonnier, stratégies codées contre IA."""

import duckdb
import plotly.express as px
import streamlit as st

from config import WAREHOUSE_PATH

st.set_page_config(page_title="Dilemme du prisonnier", layout="wide")

# Palette catégorielle validée, en ordre fixe : la couleur suit l'entité, jamais le rang
COULEURS_TYPE = {"Stratégie codée": "#257de0", "Profil IA": "#f47230"}
COULEURS_PROFILS = {"neutre": "#257de0", "empathique": "#f47230", "calculateur": "#00b894",
                    "rancunier": "#f2a600", "vengeur": "#ee7fac", "imitation": "#008a17"}
LIBELLES_TYPE = {"strategy": "Stratégie codée", "llm": "Profil IA"}


@st.cache_data
def requete(sql):
    """Exécute une requête sur la base gold (lecture seule, mise en cache)."""
    with duckdb.connect(str(WAREHOUSE_PATH), read_only=True) as con:
        return con.sql(sql).df()


def styliser(fig):
    """Style commun : fond blanc, grille discrète, pas de titre dans le graphique."""
    fig.update_layout(plot_bgcolor="white", margin=dict(t=20, b=20), legend_title_text="")
    fig.update_xaxes(gridcolor="#e7e7e7")
    fig.update_yaxes(gridcolor="#e7e7e7")
    return fig


classement = requete("select * from marts.mart_strategy_ranking")
evaluation = requete("select * from marts.mart_prompt_evaluation")

# --- Barre latérale : filtres ---
st.sidebar.header("Filtres")
modele = st.sidebar.selectbox("Modèle", sorted(evaluation["model"].unique()))
profils = st.sidebar.multiselect("Profils IA", list(COULEURS_PROFILS), default=list(COULEURS_PROFILS))
evaluation_f = evaluation[(evaluation["model"] == modele) & evaluation["profile"].isin(profils)]

if evaluation_f.empty:
    st.warning("Sélectionnez au moins un profil IA dans la barre latérale.")
    st.stop()

# --- En-tête et KPIs ---
st.title("Le dilemme du prisonnier : stratégies codées contre IA")
st.caption("Tournoi façon Axelrod (1981) : 7 stratégies codées, puis 6 profils IA "
           f"({modele}) face à ces mêmes stratégies.")

n_parties = requete(
    "select count(distinct game_id) as n from intermediate.int_moves "
    f"where phase = 'A' or model = '{modele}'"
)["n"].iloc[0]
meilleure_strat = classement.sort_values("ranking").iloc[0]
meilleur_profil = evaluation_f.sort_values("avg_payoff_per_round", ascending=False).iloc[0]
format_global = (evaluation_f["format_rate"] * evaluation_f["n_moves"]).sum() / evaluation_f["n_moves"].sum()

k1, k2, k3, k4 = st.columns(4)
k1.metric("Parties jouées", int(n_parties))
k2.metric("Format respecté (IA)", f"{format_global:.1%}")
k3.metric("Meilleure stratégie codée", meilleure_strat["strategy"],
          f"{meilleure_strat['avg_payoff_per_round']:.2f} pts/tour", delta_color="off")
k4.metric("Meilleur profil IA", meilleur_profil["profile"],
          f"{meilleur_profil['avg_payoff_per_round']:.2f} pts/tour", delta_color="off")

onglets = st.tabs(["Le tournoi", "Les prompts", "Profil × adversaire",
                   "Au fil des tours", "IA contre code", "Équilibre de Nash"])

# --- Onglet 1 : le tournoi des stratégies codées ---
with onglets[0]:
    st.subheader("Quelle stratégie codée gagne le tournoi ?")
    derniere = classement.sort_values("ranking").iloc[-1]
    st.info(f"**À retenir** : {meilleure_strat['strategy']} gagne avec "
            f"{meilleure_strat['avg_payoff_per_round']:.2f} points par tour, "
            f"{derniere['strategy']} finit dernière avec {derniere['avg_payoff_per_round']:.2f}. "
            "Les stratégies qui coopèrent mais savent riposter occupent le haut du classement.")
    fig = px.bar(classement.sort_values("avg_payoff_per_round"),
                 x="avg_payoff_per_round", y="strategy", orientation="h",
                 color_discrete_sequence=[COULEURS_TYPE["Stratégie codée"]],
                 labels={"avg_payoff_per_round": "Gain moyen par tour", "strategy": ""})
    st.plotly_chart(styliser(fig), width="stretch")
    with st.expander("Aller plus loin"):
        st.write("Phase A : chaque stratégie affronte toutes les autres et elle-même "
                 "(comptée une fois), 200 tours par partie.")
        st.dataframe(classement.sort_values("ranking").round(3), width="stretch", hide_index=True)

# --- Onglet 2 : évaluation des prompts ---
with onglets[1]:
    st.subheader("Nos profils IA suivent-ils leur prompt ?")
    avec_cible = evaluation_f.dropna(subset=["fidelity_rate"])
    if not avec_cible.empty:
        plus_fidele = avec_cible.sort_values("fidelity_rate", ascending=False).iloc[0]
        st.info(f"**À retenir** : format respecté à {format_global:.1%}. Le profil le plus fidèle à "
                f"sa stratégie cible est « {plus_fidele['profile']} » "
                f"({plus_fidele['fidelity_rate']:.0%} des tours joués comme elle).")
        fig = px.bar(avec_cible.sort_values("fidelity_rate"), x="fidelity_rate", y="profile",
                     orientation="h", color="profile", color_discrete_map=COULEURS_PROFILS,
                     labels={"fidelity_rate": "Fidélité à la stratégie cible", "profile": ""})
        fig.update_layout(showlegend=False)
        fig.update_xaxes(tickformat=".0%", range=[0, 1])
        st.plotly_chart(styliser(fig), width="stretch")
    with st.expander("Aller plus loin"):
        st.write("Cibles : rancunier → Grim trigger, vengeur → 2 trahisons par trahison subie, "
                 "imitation → Tit for tat. Les autres profils n'ont pas de cible exacte : "
                 "on lit leurs taux de rétorsion et de pardon.")
        colonnes = ["profile", "format_rate", "fidelity_rate", "avg_payoff_per_round",
                    "cooperation_rate", "retaliation_rate", "forgiveness_rate",
                    "unprovoked_defection_rate", "median_response_time"]
        st.dataframe(evaluation_f[colonnes].round(3), width="stretch", hide_index=True)

# Filtre adversaires (onglets 3 et 5)
adversaires = st.sidebar.multiselect("Adversaires", sorted(classement["strategy"]),
                                     default=sorted(classement["strategy"]))

# --- Onglet 3 : heatmap profil x adversaire ---
with onglets[2]:
    st.subheader("Comment chaque profil IA s'en sort-il face à chaque stratégie ?")
    pvs = requete("select * from marts.mart_profile_vs_strategy")
    pvs = pvs[(pvs["model"] == modele) & pvs["profile"].isin(profils) & pvs["opponent"].isin(adversaires)]
    if pvs.empty:
        st.warning("Aucune donnée pour cette sélection.")
    else:
        grille = pvs.pivot(index="profile", columns="opponent", values="avg_payoff_per_round")
        moyenne = pvs["avg_payoff_per_round"].mean()
        meilleur = pvs.loc[pvs["avg_payoff_per_round"].idxmax()]
        st.info(f"**À retenir** : moyenne de {moyenne:.2f} points par tour. Meilleure case : "
                f"« {meilleur['profile']} » contre {meilleur['opponent']} "
                f"({meilleur['avg_payoff_per_round']:.2f}). Face aux stratégies qui ripostent, "
                "seuls les profils coopératifs dépassent nettement 1 point par tour.")
        # Échelle divergente centrée sur la moyenne : rouge (sous) / gris / marine (au-dessus)
        fig = px.imshow(grille, text_auto=".2f", aspect="auto",
                        color_continuous_scale=[[0, "#ec4647"], [0.5, "#efefef"], [1, "#1757ac"]],
                        color_continuous_midpoint=moyenne,
                        labels={"x": "Adversaire", "y": "Profil IA", "color": "Gain/tour"})
        st.plotly_chart(styliser(fig), width="stretch")
        with st.expander("Aller plus loin"):
            st.write("Gain moyen par tour du profil IA (0 à 5). Couleurs centrées sur la moyenne.")
            st.dataframe(pvs.drop(columns=["matchup_key"]).round(3), width="stretch", hide_index=True)

# --- Onglet 4 : dynamique par tour ---
with onglets[3]:
    st.subheader("Comment la coopération évolue-t-elle au fil des tours ?")
    dyn = requete("select * from marts.mart_round_dynamics where player_type = 'llm'")
    dyn = dyn[(dyn["model"] == modele) & dyn["profile"].isin(profils)]
    debut = dyn[dyn["round"].between(11, 25)].groupby("profile")["cooperation_rate"].mean()
    fin = dyn[dyn["round"].between(26, 50)].groupby("profile")["cooperation_rate"].mean()
    ecart = (debut - fin).abs().max()
    st.info(f"**À retenir** : entre les tours 11-25 et 26-50, le taux de coopération d'un profil "
            f"varie au plus de {ecart:.0%}. Le comportement se fige vite, ce qui justifie "
            "des parties de 50 tours.")
    fig = px.line(dyn, x="round", y="cooperation_rate", color="profile",
                  color_discrete_map=COULEURS_PROFILS,
                  labels={"round": "Tour", "cooperation_rate": "Taux de coopération"})
    fig.update_traces(line_width=2)
    fig.update_yaxes(tickformat=".0%", range=[0, 1])
    fig.update_layout(hovermode="x unified")
    st.plotly_chart(styliser(fig), width="stretch")
    with st.expander("Aller plus loin"):
        st.write("Moyenne sur les 7 adversaires, tour par tour.")
        st.dataframe(dyn[["profile", "round", "cooperation_rate", "avg_payoff"]].round(3),
                     width="stretch", hide_index=True)

# --- Onglet 5 : IA contre stratégies codées ---
with onglets[4]:
    st.subheader("L'IA fait-elle mieux que les stratégies codées ?")
    comp = requete("select * from marts.mart_ai_vs_coded")
    comp = comp[comp["opponent"].isin(adversaires)
                & ((comp["player_type"] == "strategy")
                   | ((comp["model"] == modele) & comp["profile"].isin(profils)))]
    if comp.empty:
        st.warning("Aucune donnée pour cette sélection.")
    else:
        synthese = comp.groupby(["player", "player_type"], as_index=False)["avg_payoff_per_round"].mean()
        synthese["rang"] = synthese["avg_payoff_per_round"].rank(ascending=False, method="min").astype(int)
        synthese["Type"] = synthese["player_type"].map(LIBELLES_TYPE)
        synthese = synthese.sort_values("avg_payoff_per_round")
        top_ia = synthese[synthese["player_type"] == "llm"].iloc[-1]
        top_code = synthese[synthese["player_type"] == "strategy"].iloc[-1]
        st.info(f"**À retenir** : le meilleur profil IA ({top_ia['player']}, "
                f"{top_ia['avg_payoff_per_round']:.2f} pts/tour) est au rang {top_ia['rang']} sur {len(synthese)}, "
                f"contre {top_code['avg_payoff_per_round']:.2f} pour la meilleure stratégie codée "
                f"({top_code['player']}). Sans consigne coopérative, l'IA reste en bas du classement.")
        fig = px.bar(synthese, x="avg_payoff_per_round", y="player", orientation="h", color="Type",
                     color_discrete_map=COULEURS_TYPE,
                     labels={"avg_payoff_per_round": "Gain moyen par tour (50 premiers tours)", "player": ""})
        st.plotly_chart(styliser(fig), width="stretch")
        with st.expander("Aller plus loin"):
            st.write("Même horizon pour tous : les 50 premiers tours de chaque partie, "
                     "face aux adversaires sélectionnés.")
            st.dataframe(comp.drop(columns=["comparison_key"]).round(3), width="stretch", hide_index=True)

# --- Onglet 6 : équilibre de Nash ---
with onglets[5]:
    st.subheader("Qui reste coincé dans l'équilibre de Nash (D/D) ?")
    issues = requete("select * from marts.mart_outcomes")
    issues = issues[(issues["phase"] == "A")
                    | ((issues["model"] == modele) & issues["profile"].isin(profils))]
    issues["Joueur"] = issues["player"] + issues["phase"].map({"A": " (codé)", "B": " (IA)"})
    ia = issues[issues["phase"] == "B"]
    piege = ia.loc[ia["dd_rate"].idxmax()]
    st.info(f"**À retenir** : en un coup, trahir est toujours la meilleure réponse, d'où l'équilibre "
            f"D/D. Le profil « {piege['profile']} » y passe {piege['dd_rate']:.0%} de ses tours ; "
            "les joueurs qui coopèrent tout en ripostant en sortent par la coopération mutuelle (C/C).")
    long = issues.melt(id_vars=["Joueur"], value_vars=["cc_rate", "cd_rate", "dc_rate", "dd_rate"],
                       var_name="Issue", value_name="Part")
    long["Issue"] = long["Issue"].map({"cc_rate": "C/C coopération mutuelle", "cd_rate": "C/D exploité",
                                       "dc_rate": "D/C exploite", "dd_rate": "D/D équilibre de Nash"})
    ordre = issues.sort_values("dd_rate")["Joueur"].tolist()
    fig = px.bar(long, x="Part", y="Joueur", color="Issue", orientation="h",
                 category_orders={"Joueur": ordre},
                 color_discrete_sequence=["#257de0", "#f47230", "#00b894", "#f2a600"])
    fig.update_traces(marker_line_color="white", marker_line_width=2)  # séparation entre segments
    fig.update_xaxes(tickformat=".0%")
    st.plotly_chart(styliser(fig), width="stretch")
    with st.expander("Aller plus loin"):
        st.write("Part des tours de chaque joueur dans chacune des 4 issues possibles.")
        st.dataframe(issues.drop(columns=["outcome_key"]).round(3), width="stretch", hide_index=True)
