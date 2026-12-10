"""Journal JSON des requêtes HTTP, envoyé à journald via stderr."""

import json
import logging
import time


_journal = logging.getLogger("ecr.http")
_handler = logging.StreamHandler()
_handler.setFormatter(logging.Formatter("%(message)s"))
_journal.addHandler(_handler)
_journal.setLevel(logging.INFO)
_journal.propagate = False


def installer_journal(app, service):
    @app.middleware("http")
    async def journaliser(request, call_next):
        debut = time.monotonic()
        code = 500
        try:
            response = await call_next(request)
            code = response.status_code
            return response
        finally:
            _journal.info(json.dumps({
                "event": "http_request",
                "service": service,
                "method": request.method,
                "path": request.url.path,
                "http_status": code,
                "duration_ms": round((time.monotonic() - debut) * 1000),
                **getattr(request.state, "resultat", {}),
            }))
