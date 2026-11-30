"""Phase A : tournoi entre les stratégies codées -> bronze/coded_moves.csv."""

import csv
from itertools import combinations_with_replacement

from config import BRONZE_DIR, CODED_MOVES_PATH, N_ROUNDS_CODED
from game import COLONNES_BRONZE, calculer_game_id, jouer_partie, tours_vers_lignes
from strategies import STRATEGIES


def main():
    BRONZE_DIR.mkdir(exist_ok=True)
    tmp = CODED_MOVES_PATH.with_suffix(".csv.tmp")
    n_lignes = 0

    with open(tmp, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=COLONNES_BRONZE)
        writer.writeheader()
        # Toutes les paires, chaque stratégie contre elle-même incluse
        for nom_a, nom_b in combinations_with_replacement(STRATEGIES, 2):
            game_id = calculer_game_id("A", nom_a, nom_b)
            tours = jouer_partie(STRATEGIES[nom_a], STRATEGIES[nom_b], N_ROUNDS_CODED, game_id)
            lignes = tours_vers_lignes(tours, game_id, "A",
                                       {"a": nom_a, "b": nom_b},
                                       {"a": "strategy", "b": "strategy"})
            writer.writerows(lignes)
            n_lignes += len(lignes)

    tmp.replace(CODED_MOVES_PATH)  # renommage atomique : jamais de fichier à moitié écrit

    # Contrôle final contre le total attendu
    n = len(STRATEGIES)
    attendu = n * (n + 1) // 2 * N_ROUNDS_CODED * 2
    print(f"{n_lignes} lignes écrites dans {CODED_MOVES_PATH.name} (attendu : {attendu})")
    if n_lignes != attendu:
        raise SystemExit("Erreur : nombre de lignes inattendu")


if __name__ == "__main__":
    main()
