import json
import os
import re
import time
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any, Optional

DEFAULT_MODEL = "openai/gpt-oss-20b"
API_URL = "https://api.groq.com/openai/v1/chat/completions"


def _load_dotenv_if_needed() -> None:
    if os.environ.get("GROQ_API_KEY"):
        return
    backend_env = Path(__file__).resolve().parent.parent / ".env"
    root_env = Path(__file__).resolve().parent.parent.parent / ".env"
    for env_path in (backend_env, root_env):
        if not env_path.exists():
            continue
        for line in env_path.read_text(encoding="utf-8").splitlines():
            s = line.strip()
            if not s or s.startswith("#") or "=" not in s:
                continue
            k, v = s.split("=", 1)
            k = k.strip()
            v = v.strip().strip('"').strip("'")
            if k and k not in os.environ:
                os.environ[k] = v


def get_groq_api_key() -> str:
    _load_dotenv_if_needed()
    return os.environ.get("GROQ_API_KEY", "").strip()


def get_groq_model() -> str:
    _load_dotenv_if_needed()
    return os.environ.get("GROQ_MODEL", DEFAULT_MODEL).strip() or DEFAULT_MODEL


def is_groq_enabled() -> bool:
    return bool(get_groq_api_key())


def chat_json(
    system_prompt: str,
    user_prompt: str,
    temperature: float = 0.3,
    max_tokens: int = 512,
    retries: int = 2,
) -> Optional[dict[str, Any]]:
    api_key = get_groq_api_key()
    if not api_key:
        return None

    model = get_groq_model()
    payload: dict[str, Any] = {
        "model": model,
        "messages": [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt},
        ],
        "temperature": temperature,
        "max_tokens": max(max_tokens, 900),
    }
    if model.startswith("openai/gpt-oss"):
        payload["reasoning_effort"] = "low"
    body = json.dumps(payload).encode("utf-8")
    headers = {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json",
        "User-Agent": "CrosswordEngine/1.0",
    }

    for attempt in range(retries + 1):
        try:
            req = urllib.request.Request(API_URL, data=body, headers=headers, method="POST")
            with urllib.request.urlopen(req, timeout=25) as resp:
                data = json.loads(resp.read().decode("utf-8"))
            content = data["choices"][0]["message"]["content"]
            time.sleep(0.9)
            return _parse_json_safe(content)
        except urllib.error.HTTPError as exc:
            if exc.code in (429, 500, 502, 503, 504) and attempt < retries:
                time.sleep(4.0 * (attempt + 1))
                continue
            print(f"[groq_client] HTTP {exc.code}: {exc.reason}")
            return None
        except Exception as exc:
            if attempt < retries:
                time.sleep(1.0 * (attempt + 1))
                continue
            print(f"[groq_client] error: {exc}")
            return None
    return None


def _parse_json_safe(text: str) -> Optional[dict[str, Any]]:
    s = text.strip()
    if s.startswith("```"):
        s = re.sub(r"^```(?:json)?\s*|\s*```$", "", s, flags=re.S).strip()
    try:
        obj = json.loads(s)
        return obj if isinstance(obj, dict) else None
    except Exception:
        m = re.search(r"\{[\s\S]*\}", s)
        if not m:
            return None
        try:
            obj = json.loads(m.group(0))
            return obj if isinstance(obj, dict) else None
        except Exception:
            return None
