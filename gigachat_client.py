import json
import os
from pathlib import Path
import re
import ssl
import time
import urllib.request
import uuid

_token_cache = {"token": "", "exp": 0.0}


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
            "RqUID": str(uuid.uuid4()),
            "Authorization": f"Basic {auth_key}",
        },
    )
    with urllib.request.urlopen(req, context=ctx, timeout=15) as r:
        data = json.loads(r.read().decode("utf-8"))
        _token_cache["token"] = data["access_token"]
        _token_cache["exp"] = data.get("expires_at", (now + 1700) * 1000) / 1000.0
        return _token_cache["token"]


def ask_gigachat(prompt: str, temperature: float = 0.45) -> str:
    auth_key = load_gigachat_key()
    if not auth_key:
        raise RuntimeError("Не найден рабочий ASCII-ключ GIGACHAT_AUTH_KEY в .env")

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
            "Authorization": f"Bearer {token}",
        },
    )
    with urllib.request.urlopen(req, context=ctx, timeout=25) as r:
        res = json.loads(r.read().decode("utf-8"))
        return res["choices"][0]["message"]["content"].strip()


def parse_json_reply(raw: str) -> dict:
    clean = re.sub(r"^```[a-zA-Z]*\s*|\s*```$", "", raw.strip()).strip()
    m = re.search(r"\{.*\}", clean, flags=re.S)
    if m:
        clean = m.group(0)
    return json.loads(clean)
