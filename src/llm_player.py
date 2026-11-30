"""Joueur LLM : même signature que les stratégies codées, renvoie un dict."""

import re
import time
from datetime import datetime, timezone

from openai import OpenAI

from config import LLM_BASE_URL, LLM_MAX_TOKENS, LLM_MODEL, LLM_TEMPERATURE
from prompts import PROMPTS, formater_historique

# timeout : abandonne un appel bloqué ; max_retries : réessais automatiques
# du client openai, avec attente croissante entre deux essais (backoff)
client = OpenAI(base_url=LLM_BASE_URL, api_key="lm-studio", timeout=60, max_retries=3)

COUP_PAR_DEFAUT = "D"  # joué si la réponse est inexploitable

# Ligne 1 tolérée : "C", "D)", "**C**", "Ligne 1 : C", "Réponse : D"...
# mais pas "Coopérer" (\b exige que la lettre soit seule)
MOTIF_COUP = re.compile(r"^(?:LIGNE\s*1\s*:|R[EÉ]PONSE\s*:|ANSWER\s*:)?\s*([CD])\b")


def parser_reponse(texte):
    """Renvoie (coup, justification). coup = "" si la ligne 1 est inexploitable."""
    lignes = [l.strip() for l in (texte or "").splitlines() if l.strip()]
    if not lignes:
        return "", ""
    premiere = lignes[0].replace("*", "").replace("`", "").upper()
    trouve = MOTIF_COUP.match(premiere)
    coup = trouve.group(1) if trouve else ""
    justification = " ".join(lignes[1:])
    return coup, justification


def creer_joueur_llm(prompt_id):
    """Fabrique un joueur LLM pour un profil donné (ex. "rancunier_v1")."""
    texte_prompt = PROMPTS[prompt_id]["texte"]

    def joueur(mes_coups, coups_adverses, rng):
        historique = formater_historique(mes_coups, coups_adverses)
        debut = time.perf_counter()
        reponse = client.chat.completions.create(
            model=LLM_MODEL,
            messages=[
                {"role": "system", "content": texte_prompt},
                {"role": "user", "content": historique},
            ],
            temperature=LLM_TEMPERATURE,
            max_tokens=LLM_MAX_TOKENS,
            reasoning_effort="none",  # sinon Gemma 4 réfléchit et renvoie une réponse vide
        )
        duree = time.perf_counter() - debut
        brut = reponse.choices[0].message.content or ""
        coup, justification = parser_reponse(brut)

        return {
            "move": coup or COUP_PAR_DEFAUT,  # coup réellement joué
            "move_parsed": coup,              # vide si inexploitable
            "justification": justification,
            "raw_output": brut,
            "response_time": duree,
            "model": LLM_MODEL,
            "prompt_id": prompt_id,
            "prompt_text": texte_prompt,
            "history_shown": historique,
            "played_at": datetime.now(timezone.utc).isoformat(),
        }

    return joueur
