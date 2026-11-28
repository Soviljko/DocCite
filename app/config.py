import os
import shutil
from functools import cache
from pathlib import Path

from dotenv import load_dotenv
from openai import OpenAI

BASE_DIR = Path(__file__).resolve().parent.parent

load_dotenv(BASE_DIR / ".env")

DATA_DIR = BASE_DIR / "data"
STATIC_DIR = BASE_DIR / "static"

CHAT_MODEL = os.getenv("CHAT_MODEL", "gpt-4o-mini")
EMBEDDING_MODEL = os.getenv("EMBEDDING_MODEL", "text-embedding-3-small")
SOFFICE_PATH = shutil.which(os.getenv("SOFFICE_PATH") or "soffice")


@cache
def get_openai_client() -> OpenAI:
    return OpenAI(max_retries=5)
