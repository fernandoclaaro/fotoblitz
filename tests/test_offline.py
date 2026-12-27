"""Garantia do projeto: nada de internet, contas ou IA na nuvem dentro do programa."""
import re
import tomllib
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
FORBIDDEN_CODE = re.compile(r"https?://|\burllib\b|\brequests\b|http\.client|\bsocket\b|QtNetwork|QNetwork|websocket", re.I)
FORBIDDEN_DEPS = ("openai", "anthropic", "google-genai", "google-generativeai", "requests", "httpx", "aiohttp",
                  "boto3", "cohere", "mistralai")


def test_no_network_code_in_package():
    hits = [f"{p.relative_to(ROOT)}:{i}" for p in (ROOT / "src").rglob("*.py")
            for i, line in enumerate(p.read_text(encoding="utf-8").splitlines(), 1) if FORBIDDEN_CODE.search(line)]
    assert hits == []


def test_no_cloud_ai_dependencies():
    deps = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))["project"]["dependencies"]
    names = [re.split(r"[<>=\[ ]", d)[0].lower() for d in deps]
    assert not [n for n in names if n in FORBIDDEN_DEPS]
