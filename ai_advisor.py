import json
import os
import re
import ssl
import time
import urllib.request
import uuid
from config import HH_RESUME_PASTE

_token_cache = {"token": "", "exp": 0.0}

MY_PORTFOLIO_CONTEXT = """
Кандидат: Иван (Хабаровск, ищет удалённую работу 5/2 или 6/1).
Статус: ветеран боевых действий (СВО), группа инвалидности (двойная квота рабочих мест и госсубсидия до 200 000 ₽ для компании).
Стек и реальные проекты:
1. Verblume — Fullstack веб-платформа и PWA (Python, Flask, SQLite, JS, GigaChat API, SMTP, XML/FB2/DOCX парсинг, мессенджер с офлайн-очередью).
2. AI Code Factory — автономная система разработки с веб-панелью, удалённым управлением ПК с iPhone (WinAPI user32/kernel32, PIL), валидацией синтаксиса через AST, дифф-патчами и автопушем в GitHub.
3. HunterJob — локальный асинхронный парсер и миникарта вакансий (Python, FastAPI, Playwright, SQLite, asyncio/threading).
4. Игры на Godot 4 (GDScript / базовый C#) — процедурная генерация 3D-чанков (FastNoiseLite, шум Перлина), линейная алгебра (векторы, матрицы, кватернионы, IK, Raycast), воксельная физика, симуляция ИИ.
Опыт: около 1 года активной практической разработки, профильное высшее IT-образование (в процессе обучения).
"""


def _get_gigachat_token(auth_key: str) -> str:
    now = time.time()
    if _token_cache["token"] and now < _token_cache["exp"] - 60:
        return _token_cache["token"]

    ctx = ssl._create_unverified_context()
    req = urllib.request.Request(
        "https://" + "ngw.devices.sberbank.ru:9443" + "/api/v2/oauth",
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


def fetch_clean_text(url: str) -> str:
    req = urllib.request.Request(
        url,
        headers={
            "User-Agent": (
                "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
            )
        },
    )
    with urllib.request.urlopen(req, timeout=15) as r:
        raw = r.read().decode("utf-8", errors="ignore")
    clean = re.sub(r"<script.*?</script>|<style.*?</style>", " ", raw, flags=re.S)
    clean = re.sub(r"<[^>]+>", " ", clean)
    return re.sub(r"\s+", " ", clean).strip()[:4500]


def analyze_job(title: str, url: str) -> dict:
    raw_key = os.environ.get("GIGACHAT_AUTH_KEY", "").strip()
    auth_key = raw_key[6:].strip() if raw_key.lower().startswith("basic ") else raw_key

    try:
        page_text = fetch_clean_text(url)
    except Exception as e:
        return {"verdict": "⚠️ Не удалось скачать текст", "reason": str(e)[:120], "paste": HH_RESUME_PASTE}

    if not auth_key:
        low = page_text.lower()
        if "на месте работодателя" in low and "удалённо" not in low and "удаленно" not in low:
            return {"verdict": "❌ ПРОПУСТИТЬ (Только офис)", "reason": "Требуется работа в офисе без удалёнки.", "paste": HH_RESUME_PASTE}
        return {"verdict": "✅ МОЖНО ОТКЛИКАТЬСЯ", "reason": "Удалённый формат доступен, паста готова.", "paste": HH_RESUME_PASTE}

    prompt = (
        "Ты карьерный ассистент Python/AI-разработчика Ивана (Хабаровск, ищет ТОЛЬКО удалёнку, стек: Python, FastAPI, Flask, Telegram-боты, парсеры, AI-интеграции, Godot 4, уровень Junior / 1 год практики).\n"
        f"Вакансия: {title}\nТекст страницы:\n{page_text}\n\n"
        "Ответь строго в JSON без markdown:\n"
        '{"verdict": "✅ ОТКЛИКАТЬСЯ" или "❌ ПРОПУСТИТЬ", "reason": "1-2 коротких предложения почему (учитывай удалёнку и стек)"}'
    )

    try:
        token = _get_gigachat_token(auth_key)
        ctx = ssl._create_unverified_context()
        payload = json.dumps({
            "model": "GigaChat",
            "messages": [{"role": "user", "content": prompt}],
            "temperature": 0.3,
        }).encode("utf-8")
        req = urllib.request.Request(
            "https://" + "gigachat.devices.sberbank.ru" + "/api/v1/chat/completions",
            data=payload,
            headers={
                "Content-Type": "application/json",
                "Accept": "application/json",
                "Authorization": f"Bearer {token}",
            },
        )
        with urllib.request.urlopen(req, context=ctx, timeout=25) as r:
            res = json.loads(r.read().decode("utf-8"))
            ans = res["choices"][0]["message"]["content"].strip()
            parsed = json.loads(re.search(r"\{.*\}", ans, re.S).group(0))
            return {
                "verdict": parsed.get("verdict", "✅ ПРОВЕРЕНО"),
                "reason": parsed.get("reason", ""),
                "paste": HH_RESUME_PASTE,
            }
    except Exception as e:
        return {"verdict": "⚠️ Ошибка AI", "reason": str(e)[:120], "paste": HH_RESUME_PASTE}


def generate_hr_reply(question: str) -> dict:
    raw_key = os.environ.get("GIGACHAT_AUTH_KEY", "").strip()
    auth_key = raw_key[6:].strip() if raw_key.lower().startswith("basic ") else raw_key
    if not auth_key:
        return {"reply": "Не задан GIGACHAT_AUTH_KEY в переменных окружения Windows."}

    prompt = (
        "Ты помогаешь Python/AI-разработчику Ивану проходить первичный ИИ-скрининг на HH.ru.\n"
        f"Профиль и реальные работы Ивана:\n{MY_PORTFOLIO_CONTEXT}\n\n"
        f"Вопрос от рекрутера / ИИ-бота HH.ru:\n«{question}»\n\n"
        "Напиши короткий, уверенный, деловой ответ от первого лица (3–5 предложений). "
        "Опирайся на реальные проекты и стек Ивана, не выдумывай несуществующий коммерческий опыт, "
        "но смежные навыки переводи в реальную практику. Выдай ТОЛЬКО текст ответа без кавычек и вступлений."
    )

    try:
        token = _get_gigachat_token(auth_key)
        ctx = ssl._create_unverified_context()
        payload = json.dumps({
            "model": "GigaChat",
            "messages": [{"role": "user", "content": prompt}],
            "temperature": 0.4,
        }).encode("utf-8")
        req = urllib.request.Request(
            "https://" + "gigachat.devices.sberbank.ru" + "/api/v1/chat/completions",
            data=payload,
            headers={
                "Content-Type": "application/json",
                "Accept": "application/json",
                "Authorization": f"Bearer {token}",
            },
        )
        with urllib.request.urlopen(req, context=ctx, timeout=25) as r:
            res = json.loads(r.read().decode("utf-8"))
            reply = res["choices"][0]["message"]["content"].strip()
            return {"reply": reply}
    except Exception as e:
        return {"reply": f"Ошибка GigaChat: {str(e)[:120]}"}
