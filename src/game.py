"""Moteur de partie : fait jouer deux joueurs pendant N tours."""

import random

from config import PAYOFFS


def _normaliser(sortie):
    # Un joueur renvoie "C"/"D" (stratégie codée) ou un dict (joueur LLM)
    if isinstance(sortie, str):
        return {"move": sortie}
    return sortie


def jouer_partie(joueur_a, joueur_b, n_tours, graine):
    """Joue une partie et renvoie une liste de dicts (1 dict = 1 tour).

    graine : texte déterministe (ex. le game_id), d'où sont tirés
    les générateurs aléatoires des deux joueurs -> partie reproductible.
    """
    rng_a = random.Random(f"{graine}|a")
    rng_b = random.Random(f"{graine}|b")
    coups_a, coups_b = [], []
    score_a, score_b = 0, 0
    tours = []

    for tour in range(1, n_tours + 1):
        # Chaque joueur voit l'historique de son point de vue
        sortie_a = _normaliser(joueur_a(coups_a, coups_b, rng_a))
        sortie_b = _normaliser(joueur_b(coups_b, coups_a, rng_b))
        coup_a, coup_b = sortie_a["move"], sortie_b["move"]

        gain_a = PAYOFFS[(coup_a, coup_b)]
        gain_b = PAYOFFS[(coup_b, coup_a)]
        score_a += gain_a
        score_b += gain_b
        coups_a.append(coup_a)
        coups_b.append(coup_b)

        tours.append({
            "round": tour,
            "move_a": coup_a, "move_b": coup_b,
            "payoff_a": gain_a, "payoff_b": gain_b,
            "score_a": score_a, "score_b": score_b,
            "extra_a": sortie_a, "extra_b": sortie_b,
        })

    return tours
