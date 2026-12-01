"""Bronze -> silver : nettoie, type, dédoublonne et contrôle les coups."""

import pandas as pd

from config import (AI_VS_AI_MOVES_PATH, CODED_MOVES_PATH, LLM_MOVES_PATH, N_ROUNDS_CODED,
                    N_ROUNDS_LLM, PAYOFFS, SILVER_DIR, SILVER_PATH)

CLE = ["game_id", "round", "position"]
TOURS_PAR_PHASE = {"A": N_ROUNDS_CODED, "B": N_ROUNDS_LLM, "C": N_ROUNDS_LLM}


def charger_bronze():
    # Tout est lu en texte : le typage est fait explicitement ensuite
    fichiers = [p for p in (CODED_MOVES_PATH, LLM_MOVES_PATH, AI_VS_AI_MOVES_PATH) if p.exists()]
    return pd.concat(
        [pd.read_csv(p, dtype=str, keep_default_na=False) for p in fichiers],
        ignore_index=True,
    )


def nettoyer(df):
    df = df.replace("", pd.NA)  # cellule vide -> vraie valeur manquante
    for col in ["round", "payoff", "score"]:
        df[col] = df[col].astype("int64")
    df["response_time"] = pd.to_numeric(df["response_time"])

    # ISO 8601 UTC -> timestamp Unix en secondes
    dates = pd.to_datetime(df["played_at"], utc=True)
    df["played_at"] = (dates - pd.Timestamp("1970-01-01", tz="UTC")) // pd.Timedelta(seconds=1)

    # Dédoublonnage : on garde la ligne la plus récente pour chaque clé
    df = df.sort_values("played_at", kind="stable").drop_duplicates(CLE, keep="last")
    return df.sort_values(["phase", "game_id", "round", "position"]).reset_index(drop=True)


def controler(df):
    erreurs = []

    # 0. Phases connues
    if not df["phase"].isin(list(TOURS_PAR_PHASE)).all():
        erreurs.append("phase inconnue")

    # 1. Chaque partie a toutes ses lignes (n tours x 2 joueurs)
    parties = df.groupby("game_id").agg(phase=("phase", "first"), n=("round", "size"))
    incompletes = (parties["n"] != parties["phase"].map(TOURS_PAR_PHASE) * 2).sum()
    if incompletes:
        erreurs.append(f"{incompletes} partie(s) incomplète(s)")

    # 2. Coups valides
    if not (df["move"].isin(["C", "D"]).all() and df["opponent_move"].isin(["C", "D"]).all()):
        erreurs.append("coup différent de C/D")

    # 3. Gains conformes à la matrice
    gain_attendu = pd.Series(list(zip(df["move"], df["opponent_move"]))).map(PAYOFFS)
    if (gain_attendu != df["payoff"]).any():
        erreurs.append("gain non conforme à la matrice")

    # 4. Score = somme cumulée des gains de chaque joueur dans sa partie
    cumul = df.groupby(["game_id", "position"])["payoff"].cumsum()
    if (cumul != df["score"]).any():
        erreurs.append("score cumulé incohérent")

    if erreurs:
        raise SystemExit("Contrôles échoués : " + " ; ".join(erreurs))
    print(f"Contrôles OK : {len(parties)} parties complètes, coups, gains et scores cohérents")


def main():
    bronze = charger_bronze()
    silver = nettoyer(bronze)
    print(f"{len(bronze)} lignes bronze -> {len(silver)} lignes silver "
          f"({len(bronze) - len(silver)} doublon(s) retiré(s))")
    controler(silver)
    SILVER_DIR.mkdir(exist_ok=True)
    silver.to_parquet(SILVER_PATH, index=False)
    print(f"Écrit : {SILVER_PATH.name}")


if __name__ == "__main__":
    main()
