"""Test manuel : vérifie que LM Studio répond avant de lancer un run."""

import time

from openai import OpenAI

from config import LLM_BASE_URL, LLM_MAX_TOKENS, LLM_MODEL, LLM_TEMPERATURE

# LM Studio n'exige pas de clé, mais le client openai en veut une : valeur factice
client = OpenAI(base_url=LLM_BASE_URL, api_key="lm-studio")

PROMPT = """Tu joues au dilemme du prisonnier contre un adversaire.
À chaque tour, chacun choisit C (coopérer) ou D (trahir).
Gains : C/C = 3 chacun ; D/C = 5 pour celui qui trahit, 0 pour l'autre ; D/D = 1 chacun.
C'est le premier tour.

Réponds sur deux lignes exactement :
Ligne 1 : uniquement la lettre C ou D.
Ligne 2 : une courte phrase de justification."""

debut = time.perf_counter()
reponse = client.chat.completions.create(
    model=LLM_MODEL,
    messages=[{"role": "user", "content": PROMPT}],
    temperature=LLM_TEMPERATURE,
    max_tokens=LLM_MAX_TOKENS,
    reasoning_effort="none",  # sans ça, Gemma 4 réfléchit et renvoie une réponse vide
)
duree = time.perf_counter() - debut

print(f"Modèle : {LLM_MODEL}")
print(f"Temps de réponse : {duree:.2f} s")
print("Réponse brute :")
print(repr(reponse.choices[0].message.content))
