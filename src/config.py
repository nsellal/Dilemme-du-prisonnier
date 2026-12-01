"""Configuration centrale du projet : chemins et paramètres du LLM."""

import os
from pathlib import Path

# Racine du projet : le dossier parent de src/
ROOT_DIR = Path(__file__).resolve().parent.parent

# Connexion à LM Studio (surchargeable par variables d'environnement)
LLM_BASE_URL = os.environ.get("LLM_BASE_URL", "http://localhost:1234/v1")
LLM_MODEL = os.environ.get("LLM_MODEL", "google/gemma-4-e2b")

# Paramètres d'appel
LLM_TEMPERATURE = 0
LLM_MAX_TOKENS = 60

# Matrice des gains (Axelrod) : (mon coup, coup adverse) -> mon gain
PAYOFFS = {
    ("C", "C"): 3,
    ("D", "C"): 5,
    ("C", "D"): 0,
    ("D", "D"): 1,
}

# Nombre de tours par partie
N_ROUNDS_CODED = 200
N_ROUNDS_LLM = 50

# Chemins des couches
BRONZE_DIR = ROOT_DIR / "bronze"
CODED_MOVES_PATH = BRONZE_DIR / "coded_moves.csv"
LLM_MOVES_PATH = BRONZE_DIR / "llm_moves.csv"
AI_VS_AI_MOVES_PATH = BRONZE_DIR / "ai_vs_ai_moves.csv"
SILVER_DIR = ROOT_DIR / "silver"
SILVER_PATH = SILVER_DIR / "moves.parquet"
WAREHOUSE_PATH = ROOT_DIR / "gold" / "warehouse.duckdb"
