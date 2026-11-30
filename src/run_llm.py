"""Phase B : profils IA contre stratégies codées -> bronze/llm_moves.csv (reprenable)."""

import argparse
import csv

from config import BRONZE_DIR, LLM_MODEL, LLM_MOVES_PATH, N_ROUNDS_LLM
from game import COLONNES_BRONZE, calculer_game_id, jouer_partie, tours_vers_lignes
from llm_player import creer_joueur_llm
from prompts import PROMPTS
from strategies import STRATEGIES


def parties_deja_jouees():
    """game_id déjà présents dans le fichier de sortie (pour reprendre un run)."""
    if not LLM_MOVES_PATH.exists():
        return set()
    with open(LLM_MOVES_PATH, newline="", encoding="utf-8") as f:
        return {ligne["game_id"] for ligne in csv.DictReader(f)}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--limit", type=int, help="nombre maximum de parties à jouer")
    args = parser.parse_args()

    # Toutes les parties prévues pour ce modèle : (game_id, prompt_id, stratégie)
    prevues = [(calculer_game_id("B", p, s, LLM_MODEL), p, s)
               for p in PROMPTS for s in STRATEGIES]
    deja = parties_deja_jouees()
    a_jouer = [partie for partie in prevues if partie[0] not in deja]
    print(f"{len(prevues) - len(a_jouer)} parties déjà jouées, {len(a_jouer)} restantes")
    if args.limit:
        a_jouer = a_jouer[:args.limit]

    BRONZE_DIR.mkdir(exist_ok=True)
    nouveau_fichier = not LLM_MOVES_PATH.exists()
    # Mode "a" (append) : on ajoute à la fin, on n'écrase jamais
    with open(LLM_MOVES_PATH, "a", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=COLONNES_BRONZE)
        if nouveau_fichier:
            writer.writeheader()

        for i, (game_id, prompt_id, strat) in enumerate(a_jouer, 1):
            tours = jouer_partie(creer_joueur_llm(prompt_id), STRATEGIES[strat],
                                 N_ROUNDS_LLM, game_id)
            lignes = tours_vers_lignes(tours, game_id, "B",
                                       {"a": prompt_id, "b": strat},
                                       {"a": "llm", "b": "strategy"})
            # Une partie n'est écrite qu'une fois terminée : jamais de partie incomplète
            writer.writerows(lignes)
            f.flush()

            # Suivi en direct
            coups_llm = [t["extra_a"] for t in tours]
            format_ok = sum(c["move_parsed"] != "" for c in coups_llm) / len(coups_llm)
            temps = sum(c["response_time"] for c in coups_llm) / len(coups_llm)
            print(f"[{i}/{len(a_jouer)}] {prompt_id} vs {strat} : "
                  f"{tours[-1]['score_a']}-{tours[-1]['score_b']} | "
                  f"format {format_ok:.0%} | {temps:.2f} s/appel")

    # Contrôle final contre le total attendu
    faites = sum(gid in parties_deja_jouees() for gid, _, _ in prevues)
    print(f"Total : {faites}/{len(prevues)} parties pour {LLM_MODEL}")


if __name__ == "__main__":
    main()
