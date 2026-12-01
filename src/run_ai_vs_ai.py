"""Phase C : profils IA contre profils IA -> bronze/ai_vs_ai_moves.csv (reprenable)."""

import argparse
import csv
from itertools import combinations_with_replacement

from config import AI_VS_AI_MOVES_PATH, BRONZE_DIR, LLM_MODEL, N_ROUNDS_LLM
from game import (COLONNES_BRONZE, calculer_game_id, jouer_partie,
                  parties_deja_jouees, tours_vers_lignes)
from llm_player import creer_joueur_llm
from prompts import PROMPTS


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--limit", type=int, help="nombre maximum de parties à jouer")
    args = parser.parse_args()

    # Toutes les paires de prompts, chaque prompt contre lui-même inclus
    prevues = [(calculer_game_id("C", a, b, LLM_MODEL), a, b)
               for a, b in combinations_with_replacement(PROMPTS, 2)]
    deja = parties_deja_jouees(AI_VS_AI_MOVES_PATH)
    a_jouer = [partie for partie in prevues if partie[0] not in deja]
    print(f"{len(prevues) - len(a_jouer)} parties déjà jouées, {len(a_jouer)} restantes")
    if args.limit:
        a_jouer = a_jouer[:args.limit]

    BRONZE_DIR.mkdir(exist_ok=True)
    nouveau_fichier = not AI_VS_AI_MOVES_PATH.exists()
    # Mode "a" (append) : on ajoute à la fin, on n'écrase jamais
    with open(AI_VS_AI_MOVES_PATH, "a", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=COLONNES_BRONZE)
        if nouveau_fichier:
            writer.writeheader()

        for i, (game_id, prompt_a, prompt_b) in enumerate(a_jouer, 1):
            tours = jouer_partie(creer_joueur_llm(prompt_a), creer_joueur_llm(prompt_b),
                                 N_ROUNDS_LLM, game_id)
            lignes = tours_vers_lignes(tours, game_id, "C",
                                       {"a": prompt_a, "b": prompt_b},
                                       {"a": "llm", "b": "llm"})
            # Une partie n'est écrite qu'une fois terminée : jamais de partie incomplète
            writer.writerows(lignes)
            f.flush()
            print(f"[{i}/{len(a_jouer)}] {prompt_a} vs {prompt_b} : "
                  f"{tours[-1]['score_a']}-{tours[-1]['score_b']}")

    # Contrôle final contre le total attendu
    faites = len(parties_deja_jouees(AI_VS_AI_MOVES_PATH) & {gid for gid, _, _ in prevues})
    print(f"Total : {faites}/{len(prevues)} parties pour {LLM_MODEL}")


if __name__ == "__main__":
    main()
