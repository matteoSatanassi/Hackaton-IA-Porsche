import os
import ssl

import httpx
from dotenv import load_dotenv
from openai import OpenAI

from settings import ROOT

load_dotenv(ROOT / ".env")
MODEL = os.environ.get("LLM_MODEL", "qwen4-35b")


def create_client():
    ca_file = os.environ.get("LLM_CA_FILE")
    verify = ssl.create_default_context(cafile=ca_file) if ca_file else True
    return OpenAI(
        base_url=os.environ.get("LLM_BASE_URL", "https://4000-5ay5qc8y6.gobrev.dev/v1"),
        api_key=os.environ["LLM_API_KEY"],
        http_client=httpx.Client(verify=verify, timeout=120),
    )
