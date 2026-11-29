"""Stratégies codées du dilemme du prisonnier itératif.

Toutes ont la même signature :
    strategie(mes_coups, coups_adverses, rng) -> "C" ou "D"
- mes_coups, coups_adverses : listes des coups déjà joués ("C" / "D")
- rng : générateur aléatoire seedé (random.Random), utilisé seulement par Random
"""


def always_cooperate(mes_coups, coups_adverses, rng):
    return "C"


def always_defect(mes_coups, coups_adverses, rng):
    return "D"


def tit_for_tat(mes_coups, coups_adverses, rng):
    # Coopère au 1er tour, puis copie le dernier coup adverse
    if not coups_adverses:
        return "C"
    return coups_adverses[-1]


def grim_trigger(mes_coups, coups_adverses, rng):
    # Trahit pour toujours dès la 1re trahison adverse
    return "D" if "D" in coups_adverses else "C"


def random_strategy(mes_coups, coups_adverses, rng):
    # 50/50, reproductible grâce au rng seedé
    return "C" if rng.random() < 0.5 else "D"


def pavlov(mes_coups, coups_adverses, rng):
    # Rejoue si le dernier tour a rapporté 3 ou 5, sinon change.
    # Équivalent : C si les deux joueurs ont joué la même chose au dernier tour
    if not mes_coups:
        return "C"
    return "C" if mes_coups[-1] == coups_adverses[-1] else "D"


def tit_for_two_tats(mes_coups, coups_adverses, rng):
    # Ne trahit qu'après deux trahisons adverses consécutives
    return "D" if coups_adverses[-2:] == ["D", "D"] else "C"


def vengeur(mes_coups, coups_adverses, rng):
    # Référence pour évaluer le profil IA "vengeur" (ne joue pas en phase A) :
    # trahit si l'adversaire a trahi lors d'un des 2 derniers tours
    return "D" if "D" in coups_adverses[-2:] else "C"


# Les 7 stratégies du tournoi (phase A)
STRATEGIES = {
    "always_cooperate": always_cooperate,
    "always_defect": always_defect,
    "tit_for_tat": tit_for_tat,
    "grim_trigger": grim_trigger,
    "random": random_strategy,
    "pavlov": pavlov,
    "tit_for_two_tats": tit_for_two_tats,
}

# Stratégies cibles pour évaluer la fidélité des profils IA
CIBLES_PROFILS = {
    "rancunier": grim_trigger,
    "imitation": tit_for_tat,
    "vengeur": vengeur,
}
