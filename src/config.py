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
