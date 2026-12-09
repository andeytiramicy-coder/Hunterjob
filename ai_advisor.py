import re
import urllib.request
from config import HH_RESUME_PASTE
from gigachat_client import ask_gigachat, load_gigachat_key

GITHUB_PROFILE = "https://github.com"

MY_PORTFOLIO_CONTEXT = """
Кандидат: Иван (Хабаровск, удалённая работа 5/2 или 6/1).
Стек и реальные проекты (GitHub: https://github.com):
1. wb_stocks_service — асинхронный сервис синхронизации остатков (FBS) и кодов Честного знака для Wildberries API.
2. HunterJob — локальный асинхронный парсер и миникарта вакансий с HH.ru, Kwork, FL.ru и Habr Career.
3. Verblume — Fullstack веб-платформа и PWA (Flask, SQLite, JS, GigaChat API, парсинг документов).
4. AI Code Factory & Exchange — система разработки с веб-панелью, AST-валидацией и автопушем в GitHub.
5. my_bot — Telegram-бот на Python с асинхронной обработкой и ИИ-интеграцией.
6. Игры на Godot 4 (GDScript / C#).
Опыт: около 1 года коммерческой и пет-разработки на Python.
"""


def build_tailored_pitch(title: str, desc: str = "") -> str:
    text = f"{title} {desc}".lower()
    cases = []
    hook = "Заинтересовала ваша задача — специализируюсь на быстрой разработке и внедрении рабочих решений на Python."

    if any(k in text for k in ["wb", "wildberries", "ozon", "маркетплейс", "честный знак", "киз", "sgtin", "остатк", "склад", "1с"]):
        hook = "Заинтересовала ваша задача по автоматизации работы с маркетплейсами и API — как раз решал аналогичные задачи в продакшене."
        cases.append("• wb_stocks_service — асинхронный сервис на Python для синхронизации остатков (FBS) и кодов маркировки (КИЗ) через Wildberries API.")

    if any(k in text for k in ["парс", "скрап", "playwright", "selenium", "bs4", "beautifulsoup", "сбор данных", "мониторинг", "каталог"]):
        hook = "Заинтересовала ваша задача по парсингу и сбору данных — имею практический опыт построения асинхронных парсеров на Python."
        cases.append("• HunterJob — асинхронный парсер на Python (Playwright, BeautifulSoup, httpx, SQLite, FastAPI) для сбора и фильтрации данных.")

    if any(k in text for k in ["telegram", "телеграм", "бот", "bot", "aiogram", "telebot"]):
        hook = "Заинтересовала ваша задача по разработке Telegram-бота — собираю ботов с интеграцией API, БД и ИИ."
        cases.append("• my_bot — Telegram-бот на Python с асинхронной архитектурой и подключением внешних API.")

    if any(k in text for k in ["fastapi", "flask", "django", "backend", "бэкенд", "веб", "web", "сайт", "pwa", "ии", "ai", "llm", "gpt", "gigachat", "нейросет"]):
        hook = "Заинтересовала ваша задача по backend-разработке и интеграциям — собираю сервисы на Python от архитектуры до деплоя."
        cases.append("• Verblume — веб-платформа и PWA на Python (Flask, SQLite, JS) с интеграцией GigaChat API.")

    if not cases:
        cases.append("• AI Code Factory & Exchange — система автоматизации разработки на Python с AST-валидацией кода и интеграцией с GitHub.")

    selected_cases = "\n".join(cases[:2])
    return (
        f"Здравствуйте!\n"
        f"{hook}\n\n"
        f"Релевантный опыт из моих проектов:\n"
        f"{selected_cases}\n\n"
        f"Исходный код и проекты на GitHub: {GITHUB_PROFILE}\n"
        f"Готов обсудить детали задачи или выполнить тестовое задание.\n\n"
        f"С уважением, Иван (Telegram: @aoriastra)"
    )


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
    raise RuntimeError("Не удалось извлечь текст со страницы")


def _parse_structured_reply(raw: str, fallback_pitch: str) -> tuple[str, str, str]:
    verdict = "✅ ОТКЛИКАТЬСЯ"
    reason = "Проверено через GigaChat AI"
    pitch = ""

    m_verdict = re.search(r"VERDICT:\s*(.+)", raw, flags=re.I)
    if m_verdict:
        verdict = m_verdict.group(1).strip()

    m_reason = re.search(r"REASON:\s*(.+)", raw, flags=re.I)
    if m_reason:
        reason = m_reason.group(1).strip()

    if "PITCH:" in raw:
        pitch = raw.split("PITCH:", 1)[1].strip()
    elif "pitch:" in raw:
        pitch = raw.split("pitch:", 1)[1].strip()

    pitch = re.sub(r"^```[a-zA-Z]*\s*|\s*```$", "", pitch).strip()
    return verdict, reason, (pitch if len(pitch) > 30 else fallback_pitch)


def analyze_job(title: str, url: str, desc: str = "") -> dict:
    try:
        page_text = fetch_clean_text(url)
    except Exception as e:
        page_text = ""
        print(f"[AI Page Fetch]: {e}")

    full_context = f"{desc}\n{page_text}".strip()
    smart_fallback = build_tailored_pitch(title, full_context)

    if not load_gigachat_key():
        return {
            "verdict": "✅ МОЖНО ОТКЛИКАТЬСЯ",
            "reason": "[Шаблон — нет GIGACHAT_AUTH_KEY в .env] Текст собран по описанию.",
            "paste": smart_fallback,
        }

    prompt = (
        "Ты карьерный ассистент Python/AI-разработчика Ивана (Хабаровск, удалёнка, Junior+ / 1 год практики).\n"
        f"{MY_PORTFOLIO_CONTEXT}\n\n"
        f"Вакансия/Заказ: {title}\nПолный текст со страницы:\n{full_context[:3600]}\n\n"
        "1. Оцени, подходит ли задача (удалёнка, стек Python/API/парсинг/боты/веб/ИИ, без требований Senior/5+ лет).\n"
        "2. Напиши индивидуальное сопроводительное письмо от имени Ивана (5-7 строк): упомяни задачу из текста, приведи релевантные проекты из портфолио, укажи ссылку https://github.com"
        "Ответь строго по шаблону (без JSON и без markdown):\n"
        "VERDICT: ✅ ОТКЛИКАТЬСЯ (или ❌ ПРОПУСТИТЬ)\n"
        "REASON: 1 короткое предложение почему\n"
        "PITCH:\n"
        "текст индивидуального отклика"
    )

    try:
        raw_reply = ask_gigachat(prompt, temperature=0.5)
        verdict, reason, pitch = _parse_structured_reply(raw_reply, smart_fallback)
        return {
            "verdict": verdict,
            "reason": f"[GigaChat AI] {reason}",
            "paste": pitch,
        }
    except Exception as e:
        print(f"[GigaChat Ошибка]: {e}")
        return {
            "verdict": "⚠️ Ошибка GigaChat (использован шаблон)",
            "reason": f"[Ошибка API: {str(e)[:140]}]",
            "paste": smart_fallback,
        }


def generate_hr_reply(question: str) -> dict:
    if not load_gigachat_key():
        return {"reply": HH_RESUME_PASTE}
    prompt = (
        "Ты отвечаешь на вопрос HR-бота на HH.ru от имени кандидата Ивана (Python/AI разработчик, Хабаровск, 1 год практики).\n"
        f"{MY_PORTFOLIO_CONTEXT}\n\n"
        f"Вопрос HR-бота:\n{question}\n\n"
        "Ответь кратко и по делу (3-5 предложений), опираясь на реальные проекты Ивана."
    )
    try:
        return {"reply": ask_gigachat(prompt, temperature=0.4)}
    except Exception as e:
        print(f"[GigaChat HR Ошибка]: {e}")
        return {"reply": HH_RESUME_PASTE}
