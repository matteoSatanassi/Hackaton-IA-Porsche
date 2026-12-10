import os, httpx
import os, httpx
from dotenv import load_dotenv
from openai import OpenAI
load_dotenv()
MODEL = "qwen4-35b"
client = OpenAI(base_url="https://4000-5ay5qc8y6.gobrev.dev/v1",
                api_key=os.environ["LLM_API_KEY"],
                http_client=httpx.Client(verify=False, timeout=120))
