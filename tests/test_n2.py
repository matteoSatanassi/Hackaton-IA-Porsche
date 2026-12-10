"""
Tests du Niveau 2 — SANS réseau (RAG et LLM remplacés par monkeypatch).
Vérifie la logique de l'assistant : vérification anti-hallucination,
gestion des cas d'erreur, fallback LLM, etc.
"""

import json
import pytest
from unittest.mock import patch, MagicMock


# --- Données de test ---

RESULTATS_RAG_OK = [
    {
        "fichier": "moteur_V8T_specifications.md",
        "section": "Puissance",
        "categorie": "specification",
        "voiture": "Mistral",
        "revision": None,
        "fiabilite": "normale",
        "obsolete_remplace_par": None,
        "score": 0.72,
        "texte": "La puissance maximale du moteur V8T de la Mistral M26 est de 410 kW (557 ch) à 6 900 tr/min.",
    }
]

RESULTATS_RAG_SCORE_FAIBLE = [
    {
        "fichier": "quelque_part.md",
        "section": "",
        "categorie": "note",
        "voiture": "non_precise",
        "revision": None,
        "fiabilite": "faible",
        "obsolete_remplace_par": None,
        "score": 0.15,
        "texte": "Document peu pertinent.",
    }
]

REPONSE_LLM_OK = json.dumps({
    "statut": "ok",
    "reponse": "La puissance maximale est de 410 kW (557 ch) à 6 900 tr/min.",
    "citations": [
        {
            "fichier": "moteur_V8T_specifications.md",
            "extrait": "La puissance maximale du moteur V8T de la Mistral M26 est de 410 kW (557 ch) à 6 900 tr/min.",
        }
    ],
})

REPONSE_LLM_CHIFFRE_INVENTE = json.dumps({
    "statut": "ok",
    "reponse": "La puissance maximale est de 999 kW.",
    "citations": [
        {
            "fichier": "moteur_V8T_specifications.md",
            "extrait": "La puissance maximale du moteur V8T de la Mistral M26 est de 410 kW (557 ch) à 6 900 tr/min.",
        }
    ],
})

REPONSE_LLM_CITATION_INVENTEE = json.dumps({
    "statut": "ok",
    "reponse": "La puissance est de 410 kW.",
    "citations": [
        {
            "fichier": "fichier_inexistant.md",
            "extrait": "Ceci n'existe pas dans les documents.",
        }
    ],
})

REPONSE_LLM_JSON_INVALIDE = "Désolé, je ne peux pas répondre en JSON."


def _mock_rag_reponse(resultats, ambigu=None):
    """Simule la réponse du RAG."""
    data = {"question": "test", "resultats": resultats}
    if ambigu:
        data["ambigu"] = ambigu
    mock_resp = MagicMock()
    mock_resp.json.return_value = data
    mock_resp.raise_for_status.return_value = None
    return mock_resp


class TestReponseJuste:
    """Réponse correcte acceptée."""

    @patch("assistant.chat")
    @patch("assistant.httpx.get")
    def test_reponse_juste_acceptee(self, mock_get, mock_chat):
        mock_get.return_value = _mock_rag_reponse(RESULTATS_RAG_OK)
        mock_chat.return_value = (REPONSE_LLM_OK, "principal")

        from assistant import repondre
        rep = repondre("Quelle est la puissance du moteur ?")

        assert rep["statut"] == "ok"
        assert "410 kW" in rep["reponse"]
        assert len(rep["citations"]) == 1
        assert rep["llm"] == "principal"


class TestChiffreInvente:
    """Chiffre inventé refusé."""

    @patch("assistant.chat")
    @patch("assistant.httpx.get")
    def test_chiffre_invente_refuse(self, mock_get, mock_chat):
        mock_get.return_value = _mock_rag_reponse(RESULTATS_RAG_OK)
        mock_chat.return_value = (REPONSE_LLM_CHIFFRE_INVENTE, "principal")

        from assistant import repondre
        rep = repondre("Quelle est la puissance du moteur ?")

        assert rep["statut"] == "je_ne_sais_pas"
        assert "Nombres inventés" in rep["reponse"] or "refusée" in rep["reponse"]


class TestCitationInventee:
    """Citation inventée refusée."""

    @patch("assistant.chat")
    @patch("assistant.httpx.get")
    def test_citation_inventee_refusee(self, mock_get, mock_chat):
        mock_get.return_value = _mock_rag_reponse(RESULTATS_RAG_OK)
        mock_chat.return_value = (REPONSE_LLM_CITATION_INVENTEE, "principal")

        from assistant import repondre
        rep = repondre("Quelle est la puissance du moteur ?")

        assert rep["statut"] == "je_ne_sais_pas"


class TestJSONInvalide:
    """JSON invalide refusé."""

    @patch("assistant.chat")
    @patch("assistant.httpx.get")
    def test_json_invalide_refuse(self, mock_get, mock_chat):
        mock_get.return_value = _mock_rag_reponse(RESULTATS_RAG_OK)
        mock_chat.return_value = (REPONSE_LLM_JSON_INVALIDE, "principal")

        from assistant import repondre
        rep = repondre("Quelle est la puissance du moteur ?")

        assert rep["statut"] == "je_ne_sais_pas"
        assert "JSON" in rep["reponse"] or "refusée" in rep["reponse"]


class TestRAGVide:
    """RAG vide → je_ne_sais_pas."""

    @patch("assistant.httpx.get")
    def test_rag_vide(self, mock_get):
        mock_get.return_value = _mock_rag_reponse([])

        from assistant import repondre
        rep = repondre("Quelle est la recette des lasagnes ?")

        assert rep["statut"] == "je_ne_sais_pas"
        assert "Je ne sais pas" in rep["reponse"]


class TestRAGInjoignable:
    """RAG injoignable → erreur."""

    @patch("assistant.httpx.get")
    def test_rag_injoignable(self, mock_get):
        mock_get.side_effect = Exception("Connection refused")

        from assistant import repondre
        rep = repondre("Test")

        assert rep["statut"] == "erreur"
        assert "injoignable" in rep["reponse"]


class TestScoreSousSeuil:
    """Score sous le seuil → je_ne_sais_pas sans appel au LLM."""

    @patch("assistant.chat")
    @patch("assistant.httpx.get")
    def test_score_faible_pas_appel_llm(self, mock_get, mock_chat):
        mock_get.return_value = _mock_rag_reponse(RESULTATS_RAG_SCORE_FAIBLE)

        from assistant import repondre
        rep = repondre("Question hasardeuse")

        assert rep["statut"] == "je_ne_sais_pas"
        assert "trop faible" in rep["reponse"]
        # Le LLM ne doit PAS avoir été appelé
        mock_chat.assert_not_called()


class TestFallbackLLM:
    """Timeout du principal → le secours répond."""

    @patch("assistant.chat")
    @patch("assistant.httpx.get")
    def test_fallback_secours(self, mock_get, mock_chat):
        mock_get.return_value = _mock_rag_reponse(RESULTATS_RAG_OK)
        # Simuler que chat() a utilisé le secours
        mock_chat.return_value = (REPONSE_LLM_OK, "secours")

        from assistant import repondre
        rep = repondre("Quelle est la puissance du moteur ?")

        assert rep["statut"] == "ok"
        assert rep["llm"] == "secours"


class TestDeuxLLMEnEchec:
    """Les deux LLM en échec → degrade."""

    @patch("assistant.chat")
    @patch("assistant.httpx.get")
    def test_deux_llm_echouent(self, mock_get, mock_chat):
        mock_get.return_value = _mock_rag_reponse(RESULTATS_RAG_OK)
        mock_chat.side_effect = RuntimeError("Les deux LLM ont échoué — principal: TIMEOUT | secours: TIMEOUT")

        from assistant import repondre
        rep = repondre("Quelle est la puissance du moteur ?")

        assert rep["statut"] == "degrade"
        assert "timeout" in rep["reponse"].lower() or "indisponibles" in rep["reponse"].lower()


class TestQuestionAmbigue:
    """Question ambiguë détectée par le RAG."""

    @patch("assistant.httpx.get")
    def test_ambigu(self, mock_get):
        mock_get.return_value = _mock_rag_reponse(
            RESULTATS_RAG_OK,
            ambigu="Question ambiguë : précisez la voiture (Mistral, Sirocco).",
        )

        from assistant import repondre
        rep = repondre("Quel est le couple de serrage ?")

        assert rep["statut"] == "ambigu"
        assert "précisez" in rep["reponse"]