import json
import os
import re
import ssl
import time
import urllib.request
import uuid
from config import HH_RESUME_PASTE

_token_cache = {"token": "", "exp": 0.0}

GITHUB_PROFILE = "https://github.com/andeytiramicy-coder"

MY_PORTFOLIO_CONTEXT = """
Кандидат: Иван (Хабаровск, удалённая работа 5/2 или 6/1).
Стек и реальные проекты (GitHub: https://github.com/andeytiramicy-coder):
1. wb_stocks_service — асинхронный сервис синхронизации остатков по нескольким складам (FBS) и автоматической привязки кодов маркировки Честного знака (КИЗ / SGTIN) для Wildberries API (Python, httpx/aiohttp, CSV/API интеграции).
2. HunterJob — локальный асинхронный парсер и миникарта вакансий/заказов с мониторингом HH.ru, Kwork и Telegram (Python, FastAPI, Playwright, SQLite, asyncio).
3. Verblume — Fullstack веб-платформа и PWA (Python, Flask, SQLite, JS, GigaChat API, SMTP, XML/FB2/DOCX парсинг, мессенджер с офлайн-очередью).
4. AI Code Factory & Exchange — автономная система разработки с веб-панелью, удалённым управлением ПК с iPhone, валидацией синтаксиса через AST, дифф-патчами и автопушем в GitHub.
5. my_bot — Telegram-бот на Python с асинхронной обработкой сценариев, БД и ИИ-интеграцией.
6. Игры на Godot 4 (GDScript / C#) — процедурная генерация 3D-чанков, физика, ИИ.
Опыт: около 1 года активной коммерческой и пет-разработки на Python, быстрая сборка решений от архитектуры до деплоя.
"""


def build_tailored_pitch(title: str, desc: str = "") -> str:
    text = f"{title} {desc}".lower()
    cases = []
    hook = "Заинтересовала ваша задача — специализируюсь на быстрой разработке и внедрении рабочих решений на Python."

    if any(k in text for k in ["wb", "wildberries", "ozon", "маркетплейс", "честный знак", "киз", "sgtin", "остатк", "склад", "1с"]):
        hook = "Заинтересовала ваша задача по автоматизации работы с маркетплейсами и API — как раз решал аналогичные задачи в продакшене."
        cases.append("• wb_stocks_service — асинхронный сервис на Python для синхронизации остатков по нескольким складам (FBS) и автоматической привязки кодов маркировки Честного знака (КИЗ) через Wildberries API.")

    if any(k in text for k in ["парс", "скрап", "playwright", "selenium", "bs4", "beautifulsoup", "сбор данных", "мониторинг", "каталог"]):
        if len(cases) == 0:
            hook = "Заинтересовала ваша задача по парсингу и сбору данных — имею готовый практический опыт построения устойчивых асинхронных парсеров на Python."
        cases.append("• HunterJob — асинхронный парсер на Python (Playwright, BeautifulSoup, httpx, SQLite, FastAPI) для регулярного сбора и фильтрации данных с веб-площадок в реальном времени.")

    if any(k in text for k in ["telegram", "телеграм", "бот", "bot", "aiogram", "telebot"]):
        if len(cases) == 0:
            hook = "Заинтересовала ваша задача по разработке Telegram-бота — регулярно собираю ботов с интеграцией API, базами данных и ИИ."
        cases.append("• my_bot — Telegram-бот на Python с асинхронной архитектурой, хранением состояния в БД и подключением внешних API.")

    if any(k in text for k in ["fastapi", "flask", "django", "backend", "бэкенд", "веб", "web", "сайт", "pwa", "ии", "ai", "llm", "gpt", "gigachat", "нейросет"]):
        if len(cases) == 0:
            hook = "Заинтересовала ваша задача по backend-разработке и интеграциям — уверенно собираю сервисы на Python (FastAPI/Flask) от архитектуры до деплоя."
        cases.append("• Verblume — веб-платформа и PWA на Python (Flask, SQLite, JS) с интеграцией ИИ (GigaChat API), парсингом документов и мессенджером.")

    if not cases or any(k in text for k in ["автоматиз", "скрипт", "интеграц", "api", "github", "git"]):
        if len(cases) < 2:
            cases.append("• AI Code Factory & Exchange — система автоматизации разработки на Python с AST-валидацией кода, API-интеграциями и автосинхронизацией с GitHub.")

    selected_cases = "\n".join(cases[:2])
    return (
        f"Здравствуйте!\n"
        f"{hook}\n\n"
        f"Релевантный опыт из моих проектов:\n"
        f"{selected_cases}\n\n"
        f"Исходный код и другие проекты на GitHub: {GITHUB_PROFILE}\n"
        f"Готов оперативно обсудить детали задачи или выполнить небольшое тестовое задание.\n\n"
        f"С уважением, Иван (Telegram: @aoriastra)"
    )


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


def _extract_main_section(raw_html: str) -> str:
    patterns = [
        r'data-qa="vacancy-description"[^>]*>(.*?)</div>',
        r'class="[^"]*(?:vacancy-description|wants-card__description|b-post__txt|job-description)[^"]*"[^>]*>(.*?)</(?:div|section)>',
        r"<main[^>]*>(.*?)</main>",
        r"<article[^>]*>(.*?)</article>",
    ]
    for pat in patterns:
        m = re.search(pat, raw_html, flags=re.S | re.I)
        if m and len(m.group(1)) > 120:
            return m.group(1)
    return raw_html


def _fetch_via_playwright(url: str) -> str:
    try:
        from playwright.sync_api import sync_playwright
        with sync_playwright() as p:
            browser = p.chromium.launch(headless=True)
            page = browser.new_page(
                user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"
            )
            page.goto(url, wait_until="domcontentloaded", timeout=20000)
            page.wait_for_timeout(1800)
            for sel in ("[data-qa='vacancy-description']", ".vacancy-description", ".wants-card__description-text", "main", "body"):
                loc = page.locator(sel).first
                if loc.count() > 0:
                    txt = loc.inner_text().strip()
                    if len(txt) > 100:
                        browser.close()
                        return re.sub(r"\s+", " ", txt)[:4500]
            browser.close()
    except Exception:
        pass
    return ""


def fetch_clean_text(url: str) -> str:
    try:
        req = urllib.request.Request(
            url,
            headers={
                "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36",
                "Accept-Language": "ru-RU,ru;q=0.9,en;q=0.8",
            },
        )
        with urllib.request.urlopen(req, timeout=12) as r:
            raw = r.read().decode("utf-8", errors="ignore")
        section = _extract_main_section(raw)
        clean = re.sub(r"<script.*?</script>|<style.*?</style>", " ", section, flags=re.S | re.I)
        clean = re.sub(r"<[^>]+>", " ", clean)
        clean = re.sub(r"\s+", " ", clean).strip()
        if len(clean) >= 180 and "пожалуйста, включите javascript" not in clean.lower():
            return clean[:4500]
    except Exception:
        pass

    pw_text = _fetch_via_playwright(url)
    if pw_text:
        return pw_text
    raise RuntimeError("Не удалось извлечь текст со страницы (защита от ботов или пустой ответ)")


def analyze_job(title: str, url: str, desc: str = "") -> dict:
    raw_key = os.environ.get("GIGACHAT_AUTH_KEY", "").strip()
    auth_key = raw_key[6:].strip() if raw_key.lower().startswith("basic ") else raw_key
    fallback_pitch = build_tailored_pitch(title, desc)

    try:
        page_text = fetch_clean_text(url)
    except Exception as e:
        return {
            "verdict": "⚠️ Текст не скачан (отклик собран по заголовку)",
            "reason": str(e)[:120],
            "paste": fallback_pitch,
        }

    full_context = f"{desc}\n{page_text}".strip()
    smart_fallback = build_tailored_pitch(title, full_context)

    if not auth_key:
        low = page_text.lower()
        if "на месте работодателя" in low and "удалённо" not in low and "удаленно" not in low:
            return {
                "verdict": "❌ ПРОПУСТИТЬ (Только офис)",
                "reason": "Требуется работа в офисе без удалёнки.",
                "paste": smart_fallback,
            }
        return {
            "verdict": "✅ МОЖНО ОТКЛИКАТЬСЯ",
            "reason": "Подобран персональный отклик под стек вакансии.",
            "paste": smart_fallback,
        }

    prompt = (
        "Ты карьерный ассистент Python/AI-разработчика Ивана (Хабаровск, ищет ТОЛЬКО удалёнку, уровень Junior+ / 1 год практики).\n"
        f"{MY_PORTFOLIO_CONTEXT}\n\n"
        f"Вакансия: {title}\nОписание:\n{full_context[:3500]}\n\n"
        "1. Оцени, подходит ли вакансия (удалёнка/РФ, адекватный стек Python/API/парсинг/боты/веб, без требования Senior/5+ лет и без чистого 1С/PHP/Java).\n"
        "2. Напиши короткое, живое, индивидуальное сопроводительное письмо от имени Ивана (5-7 строк) строго под задачи этой вакансии: "
        "начни с того, как Иван уже решал похожую задачу, приведи 1-2 самых подходящих проекта из списка выше (wb_stocks_service, HunterJob, Verblume, AI Code Factory, my_bot), "
        "укажи ссылку https://github.com и предложи показать код или сделать тестовое. Без воды и шаблонных фраз.\n"
        "Ответь строго в JSON без markdown:\n"
        '{"verdict": "✅ ОТКЛИКАТЬСЯ" или "❌ ПРОПУСТИТЬ", "reason": "1 короткое предложение почему", "paste": "текст индивидуального отклика"}'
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
            ans = res["choices"][0]["message"]["content"].strip()
            parsed = json.loads(re.search(r"\{.*\}", ans, re.S).group(0))
            return {
                "verdict": parsed.get("verdict", "✅ ПРОВЕРЕНО"),
                "reason": parsed.get("reason", ""),
                "paste": parsed.get("paste") or smart_fallback,
            }
    except Exception as e:
        return {
            "verdict": "⚠️ AI недоступен (использован умный шаблон)",
            "reason": str(e)[:120],
            "paste": smart_fallback,
        }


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
