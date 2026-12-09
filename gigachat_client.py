import json
import os
from pathlib import Path
import ssl
import time
import urllib.error
import urllib.request
import uuid

_token_cache = {"token": "", "exp": 0.0}
OLLAMA_BASE = "http://127.0.0.1:11434"
BROWSER_UA = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
    "AppleWebKit/537.36 (KHTML, like Gecko) "
    "Chrome/131.0.0.0 Safari/537.36"
)


def _is_valid_ascii_key(val: str) -> bool:
    if not val or len(val) < 20:
        return False
    try:
        val.encode("ascii")
        return True
    except UnicodeEncodeError:
        return False


def load_gigachat_key() -> str:
    raw = os.environ.get("GIGACHAT_AUTH_KEY", "").strip()
    clean_env = raw[6:].strip() if raw.lower().startswith("basic ") else raw
    if _is_valid_ascii_key(clean_env):
        return clean_env

    here = Path(__file__).resolve().parent
    candidates = [here / ".env"] + sorted(here.parent.glob("*/.env"))
    for p in candidates:
        if not p.exists():
            continue
        for line in p.read_text("utf-8", errors="ignore").splitlines():
            s = line.strip()
            if s.startswith("GIGACHAT_AUTH_KEY=") and not s.startswith("#"):
                val = s.split("=", 1)[1].strip().strip('"').strip("'")
                val = val[6:].strip() if val.lower().startswith("basic ") else val
                if _is_valid_ascii_key(val):
                    os.environ["GIGACHAT_AUTH_KEY"] = val
                    return val
    return ""


def get_ollama_model() -> str:
    preferred = os.environ.get("OLLAMA_MODEL", "").strip()
    try:
        req = urllib.request.Request(f"{OLLAMA_BASE}/api/tags")
        with urllib.request.urlopen(req, timeout=2) as r:
            data = json.loads(r.read().decode("utf-8", errors="ignore"))
        models = [m.get("name", "") for m in data.get("models", []) if m.get("name")]
        if not models:
            return ""
        if preferred and preferred in models:
            return preferred
        for kw in ("qwen2.5", "qwen", "llama", "gemma", "mistral", "deepseek"):
            for m in models:
                if kw in m.lower() and "embed" not in m.lower():
                    return m
        return models[0]
    except Exception:
        return ""


def ask_ollama(prompt: str, temperature: float = 0.45) -> tuple[str, str]:
    model = get_ollama_model()
    if not model:
        raise RuntimeError("Локальная Ollama не запущена или нет моделей")

    payload = json.dumps({
        "model": model,
        "messages": [{"role": "user", "content": prompt}],
        "stream": False,
        "options": {"temperature": temperature, "num_ctx": 8192},
    }).encode("utf-8")

    req = urllib.request.Request(
        f"{OLLAMA_BASE}/api/chat",
        data=payload,
        headers={"Content-Type": "application/json"},
    )
    with urllib.request.urlopen(req, timeout=60) as r:
        data = json.loads(r.read().decode("utf-8", errors="ignore"))
    reply = (data.get("message", {}).get("content") or "").strip()
    if not reply:
        raise RuntimeError(f"Ollama ({model}) вернула пустой ответ")
    return reply, f"Ollama: {model}"


def get_gigachat_token(auth_key: str) -> str:
    now = time.time()
    if _token_cache["token"] and now < _token_cache["exp"] - 60:
        return _token_cache["token"]

    ctx = ssl._create_unverified_context()
    req = urllib.request.Request(
        "https://sberbank.ru",
        data=b"scope=GIGACHAT_API_PERS",
        headers={
            "Content-Type": "application/x-www-form-urlencoded",
            "Accept": "application/json",
            "User-Agent": BROWSER_UA,
            "RqUID": str(uuid.uuid4()),
            "Authorization": f"Basic {auth_key}",
        },
    )
    try:
        with urllib.request.urlopen(req, context=ctx, timeout=15) as r:
            body = r.read().decode("utf-8", errors="ignore")
    except urllib.error.HTTPError as e:
        err_body = e.read().decode("utf-8", errors="ignore")
        raise RuntimeError(f"OAuth HTTP {e.code}: {err_body[:120]}")

    if not body.strip() or body.lstrip().startswith("<"):
        raise RuntimeError("WAF Сбербанка заблокировал OAuth-запрос")
    data = json.loads(body)
    _token_cache["token"] = data["access_token"]
    _token_cache["exp"] = data.get("expires_at", (now + 1700) * 1000) / 1000.0
    return _token_cache["token"]


def ask_ai(prompt: str, temperature: float = 0.45) -> tuple[str, str]:
    ollama_err = ""
    if get_ollama_model():
        try:
            return ask_ollama(prompt, temperature=temperature)
        except Exception as e:
            ollama_err = str(e)

    auth_key = load_gigachat_key()
    if not auth_key:
        if ollama_err:
            raise RuntimeError(f"Ollama ошибка: {ollama_err}")
        raise RuntimeError("Запусти Ollama на ПК (или добавь GIGACHAT_AUTH_KEY)")

    token = get_gigachat_token(auth_key)
    ctx = ssl._create_unverified_context()
    payload = json.dumps({
        "model": "GIGACHAT_MAX" if os.environ.get("GIGACHAT_MAX") else "GigaChat",
        "messages": [{"role": "user", "content": prompt}],
        "temperature": temperature,
    }).encode("utf-8")

    req = urllib.request.Request(
        "https://giga.chat",
        data=payload,
        headers={
            "Content-Type": "application/json",
            "Accept": "application/json",
            "User-Agent": BROWSER_UA,
            "Authorization": f"Bearer {token}",
        },
    )
    with urllib.request.urlopen(req, context=ctx, timeout=25) as r:
        body = r.read().decode("utf-8", errors="ignore")
    if not body.strip() or body.lstrip().startswith("<"):
        raise RuntimeError("WAF заблокировал GigaChat API")
    res = json.loads(body)
    return res["choices"][0]["message"]["content"].strip(), "GigaChat AI"


def ask_gigachat(prompt: str, temperature: float = 0.45) -> str:
    text, _ = ask_ai(prompt, temperature=temperature)
    return text
