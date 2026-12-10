"""Tests d'acceptation N4 sur les URL HTTPS du déploiement."""

import argparse
from concurrent.futures import ThreadPoolExecutor
import json
import math
import threading
import time
import unittest
from urllib.parse import urlencode, urlsplit
from urllib.request import Request, urlopen


class ProductionChecks(unittest.TestCase):
    def request_json(self, base_url, path, payload=None):
        body = json.dumps(payload).encode() if payload is not None else None
        request = Request(
            base_url.rstrip("/") + path,
            data=body,
            headers={"Accept": "application/json", "Content-Type": "application/json"},
        )
        with urlopen(request, timeout=self.config.timeout) as response:
            self.assertEqual(response.status, 200)
            self.assertEqual(urlsplit(response.url).scheme, "https")
            return json.load(response)

    def ask(self):
        return self.request_json(
            self.config.app_url, "/ask", {"question": self.config.question}
        )

    def assert_sourced_answer(self, result, model):
        self.assertEqual(result["statut"], "ok", result.get("reponse"))
        self.assertEqual(result["llm"], model)
        self.assertTrue(result["reponse"].strip())
        self.assertTrue(result["citations"], "La réponse doit citer une source.")
        for citation in result["citations"]:
            self.assertTrue(citation["fichier"].strip())
            self.assertTrue(citation["extrait"].strip())

    def test_health(self):
        for base_url in (self.config.app_url, self.config.rag_url):
            with self.subTest(url=base_url):
                result = self.request_json(base_url, "/health")
                self.assertEqual(result["status"], "ok")

    def test_rag_search(self):
        query = urlencode({"q": self.config.question, "k": 5})
        result = self.request_json(self.config.rag_url, f"/search?{query}")
        self.assertTrue(result["resultats"], "Aucun passage retourné par le RAG.")
        self.assertTrue(result["resultats"][0]["fichier"].strip())

    def test_three_concurrent_users(self):
        start = threading.Barrier(3)

        def timed_request():
            start.wait(timeout=self.config.timeout)
            started = time.monotonic()
            result = self.ask()
            return result, time.monotonic() - started

        with ThreadPoolExecutor(max_workers=3) as pool:
            users = [pool.submit(timed_request) for _ in range(3)]
            for number, user in enumerate(users, start=1):
                with self.subTest(user=number):
                    result, elapsed = user.result()
                    print(f"Utilisateur {number} : {elapsed:.2f} s", flush=True)
                    self.assert_sourced_answer(result, "principal")
                    self.assertLess(elapsed, self.config.max_latency)

    def test_primary_down(self):
        started = time.monotonic()
        self.assert_sourced_answer(self.ask(), "secours")
        self.assertLess(time.monotonic() - started, self.config.max_latency)

    def test_rag_down(self):
        result = self.ask()
        self.assertEqual(result["statut"], "erreur")
        self.assertRegex(result["reponse"], r"(?i)RAG.*(?:injoignable|indisponible)")
        self.assertEqual(result["citations"], [])


def main():
    phases = {
        "normal": ("test_health", "test_rag_search", "test_three_concurrent_users"),
        "primary-down": ("test_primary_down",),
        "rag-down": ("test_rag_down",),
    }
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("phase", choices=phases)
    parser.add_argument("--app-url", required=True)
    parser.add_argument("--rag-url", required=True)
    parser.add_argument("--question", required=True, help="Question validée sur le corpus")
    parser.add_argument("--max-latency", type=float, default=10)
    parser.add_argument("--timeout", type=float, default=60)
    config = parser.parse_args()
    for url in (config.app_url, config.rag_url):
        parsed = urlsplit(url)
        if parsed.scheme != "https" or not parsed.hostname or parsed.query or parsed.fragment:
            parser.error("Les URL de base doivent être en HTTPS, sans query ni fragment.")
    if not all(math.isfinite(value) and value > 0 for value in (config.timeout, config.max_latency)):
        parser.error("Les durées doivent être positives et finies.")
    if not config.question.strip():
        parser.error("La question est obligatoire.")

    checks = unittest.TestSuite()
    for name in phases[config.phase]:
        check = ProductionChecks(name)
        check.config = config
        checks.addTest(check)
    return 0 if unittest.TextTestRunner(verbosity=2).run(checks).wasSuccessful() else 1


if __name__ == "__main__":
    raise SystemExit(main())
