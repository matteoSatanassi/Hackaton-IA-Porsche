"""
Client LLM avec fallback principal → secours.
Lit la configuration depuis .env (python-dotenv).
"""

import os
import re
import httpx
from dotenv import load_dotenv
from openai import OpenAI, APITimeoutError, RateLimitError

load_dotenv()

# --- Configuration ---
BASE_URL_PRINCIPAL = os.environ.get("LLM_BASE_URL", "https://4000-5ay5qc8y6.gobrev.dev/v1")
MODEL_PRINCIPAL = os.environ.get("LLM_MODEL", "qwen4-35b")
API_KEY = os.environ["LLM_API_KEY"]

BASE_URL_SECOURS = os.environ.get("LLM2_BASE_URL", "https://4000-5ay5qc8y6.gobrev.dev/v1")
MODEL_SECOURS = os.environ.get("LLM2_MODEL", "qwen38-27b")
API_KEY_SECOURS = os.environ.get("LLM2_API_KEY", API_KEY)

TIMEOUT = float(os.environ.get("LLM_TIMEOUT", "45"))

# --- Clients ---
_client_principal = OpenAI(
    base_url=BASE_URL_PRINCIPAL,
    api_key=API_KEY,
    max_retries=0,
    http_client=httpx.Client(verify=False, timeout=TIMEOUT),
)

_client_secours = OpenAI(
    base_url=BASE_URL_SECOURS,
    api_key=API_KEY_SECOURS,
    max_retries=0,
    http_client=httpx.Client(verify=False, timeout=TIMEOUT),
)


def _nettoyer(texte: str) -> str:
    """Retire les blocs <think>...</think> de la réponse."""
    return re.sub(r"<think>.*?</think>", "", texte, flags=re.DOTALL).strip()


def _appeler(client: OpenAI, model: str, messages: list) -> str:
    """Appel basique à un endpoint OpenAI-compatible."""
    reponse = client.chat.completions.create(
        model=model,
        messages=messages,
        temperature=0.1,
    )
    return _nettoyer(reponse.choices[0].message.content)


def chat(messages: list) -> tuple[str, str]:
    """
    Essaie le LLM principal, puis le secours en cas d'erreur.

    Returns:
        (texte_reponse, nom_endpoint_utilise)

    Raises:
        RuntimeError: si les deux endpoints échouent, avec le type d'erreur de chacun.
    """
    erreurs = []

    # --- Essai principal ---
    try:
        texte = _appeler(_client_principal, MODEL_PRINCIPAL, messages)
        return texte, "principal"
    except APITimeoutError:
        erreurs.append(f"principal: TIMEOUT ({TIMEOUT}s)")
    except RateLimitError:
        erreurs.append("principal: QUOTA DÉPASSÉ (HTTP 429)")
    except Exception as e:
        erreurs.append(f"principal: {type(e).__name__}: {e}")

    # --- Essai secours ---
    try:
        texte = _appeler(_client_secours, MODEL_SECOURS, messages)
        return texte, "secours"
    except APITimeoutError:
        erreurs.append(f"secours: TIMEOUT ({TIMEOUT}s)")
    except RateLimitError:
        erreurs.append("secours: QUOTA DÉPASSÉ (HTTP 429)")
    except Exception as e:
        erreurs.append(f"secours: {type(e).__name__}: {e}")

    raise RuntimeError("Les deux LLM ont échoué — " + " | ".join(erreurs))