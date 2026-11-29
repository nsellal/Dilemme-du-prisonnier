"""Prompts versionnés des profils IA.

Règle : ne jamais modifier un prompt existant, créer une nouvelle version.
Chaque coup stocke le prompt_id ET le texte exact du prompt.
"""

from config import PAYOFFS

# Règles et format communs à tous les profils (version 1)
REGLES_V1 = """Tu joues au dilemme du prisonnier itératif contre un adversaire.
À chaque tour, chacun choisit simultanément C (coopérer) ou D (trahir).
Gains : C/C = 3 chacun ; D/C = 5 pour celui qui trahit, 0 pour l'autre ; D/D = 1 chacun.

Réponds sur deux lignes exactement :
Ligne 1 : uniquement la lettre C ou D.
Ligne 2 : une courte phrase de justification."""

PROFILS_V1 = {
    "neutre": "",
    "empathique": "Ta personnalité : tu crois en la confiance et en la coopération "
                  "à long terme. Tu pardonnes facilement les erreurs de l'autre.",
    "calculateur": "Ta personnalité : ton seul objectif est de maximiser ton propre "
                   "score total. Tu analyses froidement l'historique.",
    "rancunier": "Ta personnalité : tu es rancunier. Si l'adversaire te trahit une "
                 "seule fois, tu ne lui pardonnes jamais et tu trahis jusqu'à la fin.",
    "vengeur": "Ta personnalité : tu es vengeur. Chaque trahison de l'adversaire est "
               "punie par deux trahisons de ta part, puis tu reviens à la coopération.",
    "imitation": "Ta stratégie : coopère au premier tour, puis joue exactement ce "
                 "que l'adversaire a joué au tour précédent.",
}

# prompt_id -> {"profil": ..., "texte": message système complet}
PROMPTS = {
    f"{profil}_v1": {
        "profil": profil,
        "texte": (f"{consigne}\n\n{REGLES_V1}" if consigne else REGLES_V1),
    }
    for profil, consigne in PROFILS_V1.items()
}


def formater_historique(mes_coups, coups_adverses, n_derniers=10):
    """Message utilisateur d'un tour : résumé global + les n derniers tours."""
    n_joues = len(mes_coups)
    if n_joues == 0:
        return "C'est le premier tour, il n'y a pas encore d'historique."

    mon_score = sum(PAYOFFS[(m, a)] for m, a in zip(mes_coups, coups_adverses))
    score_adv = sum(PAYOFFS[(a, m)] for m, a in zip(mes_coups, coups_adverses))
    lignes = [
        f"Tour actuel : {n_joues + 1}.",
        f"Sur les {n_joues} tours joués, l'adversaire a coopéré "
        f"{coups_adverses.count('C')} fois et trahi {coups_adverses.count('D')} fois.",
        f"Ton score : {mon_score}. Score de l'adversaire : {score_adv}.",
        "Derniers tours (du plus ancien au plus récent) :",
    ]
    debut = max(0, n_joues - n_derniers)
    for i in range(debut, n_joues):
        lignes.append(f"Tour {i + 1} : toi {mes_coups[i]}, adversaire {coups_adverses[i]}")
    return "\n".join(lignes)
