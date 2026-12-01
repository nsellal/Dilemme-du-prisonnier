"""Moteur de partie : fait jouer deux joueurs pendant N tours."""

import csv
import hashlib
import random
from datetime import datetime, timezone

from config import PAYOFFS

COLONNES_LLM = ["model", "prompt_id", "prompt_text", "history_shown",
                "raw_output", "move_parsed", "justification", "response_time"]

COLONNES_BRONZE = ["game_id", "phase", "round", "position", "player", "player_type",
                   "opponent", "opponent_type", "move", "opponent_move",
                   "payoff", "score", "played_at"] + COLONNES_LLM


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


def calculer_game_id(phase, joueur_a, joueur_b, model=""):
    """ID déterministe : 12 premiers caractères du MD5 de 'phase|a|b|model'."""
    cle = f"{phase}|{joueur_a}|{joueur_b}|{model}"
    return hashlib.md5(cle.encode("utf-8")).hexdigest()[:12]


def parties_deja_jouees(chemin):
    """game_id déjà présents dans un fichier bronze (pour reprendre un run)."""
    if not chemin.exists():
        return set()
    with open(chemin, newline="", encoding="utf-8") as f:
        return {ligne["game_id"] for ligne in csv.DictReader(f)}


def tours_vers_lignes(tours, game_id, phase, noms, types):
    """Transforme une partie en lignes bronze : 2 lignes par tour (une par joueur).

    noms, types : dicts {"a": ..., "b": ...}
    """
    maintenant = datetime.now(timezone.utc).isoformat()
    lignes = []
    for t in tours:
        for pos, adv in (("a", "b"), ("b", "a")):
            extra = t[f"extra_{pos}"]
            ligne = {
                "game_id": game_id, "phase": phase, "round": t["round"], "position": pos,
                "player": noms[pos], "player_type": types[pos],
                "opponent": noms[adv], "opponent_type": types[adv],
                "move": t[f"move_{pos}"], "opponent_move": t[f"move_{adv}"],
                "payoff": t[f"payoff_{pos}"], "score": t[f"score_{pos}"],
                "played_at": extra.get("played_at", maintenant),
            }
            # Colonnes LLM : remplies seulement si le joueur est un LLM
            for col in COLONNES_LLM:
                ligne[col] = extra.get(col, "")
            lignes.append(ligne)
    return lignes
