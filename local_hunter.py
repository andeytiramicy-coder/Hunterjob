import asyncio
import html
import json
import os
import re
import sqlite3
import httpx
import pyperclip
from bs4 import BeautifulSoup
from winotify import Notification, audio

# === НАСТРОЙКИ ===
KEYWORDS = ["python", "telegram", "бот", "парсер", "godot", "c#"]
CHECK_INTERVAL = 600  # Проверка каждые 10 минут (600 сек)

REPLY_TEMPLATE = (
    "Здравствуйте! Заинтересовал ваш проект «{title}». "
    "Имею опыт разработки на Python/C#, готов обсудить детали и приступить к задаче. "
    "Подскажите, актуально ли еще предложение?"
)

# === БАЗА ПРОСМОТРЕННОГО ===
conn = sqlite3.connect("local_seen.db")
conn.execute("CREATE TABLE IF NOT EXISTS jobs (id TEXT PRIMARY KEY)")
conn.commit()


def is_new(job_id: str) -> bool:
    cur = conn.execute("SELECT 1 FROM jobs WHERE id = ?", (job_id,))
    if cur.fetchone():
        return False
    conn.execute("INSERT INTO jobs (id) VALUES (?)", (job_id,))
    conn.commit()
    return True


def match_keywords(text: str) -> bool:
    text_low = text.lower()
    return any(kw.lower() in text_low for kw in KEYWORDS)


# === СОХРАНЕНИЕ В ЛОКАЛЬНЫЙ HTML-ФАЙЛ ===
def save_to_html(source: str, title: str, price: str, link: str, paste: str):
    file_exists = os.path.exists("found_jobs.html")
    with open("found_jobs.html", "a", encoding="utf-8") as f:
        if not file_exists:
            f.write(
                "<meta charset='utf-8'><body style='background:#121212;color:#eee;font-family:sans-serif;padding:20px'>"
                "<h2>Найденные заказы</h2>"
            )
        f.write(
            f"<div style='border:1px solid #333;padding:15px;margin-bottom:15px;border-radius:8px;background:#1e1e1e'>"
            f"<b>[{html.escape(source)}] {html.escape(title)}</b> — "
            f"<span style='color:#4caf50'>{html.escape(price)}</span><br><br>"
            f"<a href='{link}' target='_blank' style='color:#64b5f6'>Открыть заказ в браузере</a><br><br>"
            f"<textarea rows='3' style='width:100%;background:#2b2b2b;color:#fff;border:1px solid #444;padding:8px'>"
            f"{html.escape(paste)}</textarea></div>"
        )


# === УВЕДОМЛЕНИЕ WINDOWS + КОПИРОВАНИЕ ПАСТЫ ===
def notify_windows(source: str, title: str, price: str, link: str):
    paste = REPLY_TEMPLATE.format(title=title)
    pyperclip.copy(paste)
    save_to_html(source, title, price, link, paste)

    toast = Notification(
        app_id="Охотник за заказами",
        title=f"{source} | {price}",
        msg=f"{title}\n(Паста уже скопирована в буфер обмена!)",
        duration="long",
    )
    toast.set_audio(audio.Default, loop=False)
    toast.add_actions(label="Открыть заказ", launch=link)
    toast.show()


# === ПРОВЕРКА HH.RU (через обычную выдачу поиска) ===
async def check_hh(client: httpx.AsyncClient):
    from config import SEARCH_QUERIES
    url = "https://hh.ru"
    headers = {
        "User-Agent": (
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
            " (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36"
        ),
        "Accept-Language": "ru-RU,ru;q=0.9",
    }
    for query in SEARCH_QUERIES:
        for page_idx in range(3):
            params = {
                "text": query,
                "area": 113,
                "schedule": "remote",
                "experience": ["noExperience", "between1And3"],
                "order_by": "publication_time",
                "items_on_page": 100,
                "page": page_idx,
            }
            try:
                resp = await client.get(
                    url, params=params, headers=headers, follow_redirects=True, timeout=15
                )
                if resp.status_code != 200:
                    print(f"[HH | {query}] Статус: {resp.status_code}")
                    break

                soup = BeautifulSoup(resp.text, "html.parser")
                links = soup.select("a[data-qa='serp-item__title']")
                print(f"[HH | {query} | стр.{page_idx + 1}] Найдено карточек: {len(links)}")
                if not links:
                    break

                for a in links:
                    href = a.get("href", "").split("?")[0]
                    vac_id_match = re.search(r"/vacancy/(\d+)", href)
                    if not vac_id_match:
                        continue
                    job_id = f"hh_{vac_id_match.group(1)}"
                    if not is_new(job_id):
                        continue

                    title = a.get_text(strip=True)
                    card = a.find_parent(attrs={"data-qa": "vacancy-serp__vacancy"})
                    sal_tag = (
                        card.select_one("[data-qa='vacancy-serp__vacancy-compensation']")
                        if card
                        else None
                    )
                    salary = sal_tag.get_text(" ", strip=True) if sal_tag else "ЗП не указана"

                    print(f"[HH] Новая вакансия: {title}")
                    notify_windows("HH.ru", title, salary, href)
                    await asyncio.sleep(0.5)
            except Exception as e:
                print(f"Ошибка HH ({query}): {e}")
                break


# === ПРОВЕРКА KWORK (через прямой AJAX-запрос биржи) ===
async def check_kwork(client: httpx.AsyncClient):
    url = "https://kwork.ru"
    headers = {
        "User-Agent": (
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
            " (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36"
        ),
        "X-Requested-With": "XMLHttpRequest",
        "Accept": "application/json, text/javascript, */*; q=0.01",
    }
    try:
        resp = await client.post(
            url, data={"page": 1}, headers=headers, follow_redirects=True, timeout=15
        )
        if resp.status_code != 200:
            print(f"[Kwork] Статус: {resp.status_code}")
            return

        data = resp.json()
        wants = (
            data.get("data", {}).get("pagination", {}).get("data", [])
            or data.get("data", {}).get("wants", [])
        )
        print(f"[Kwork] Проверено проектов: {len(wants)}")

        for item in wants:
            job_id = f"kw_{item.get('id')}"
            title = item.get("name", "Без названия")
            desc = item.get("description", "")

            if not match_keywords(f"{title} {desc}") or not is_new(job_id):
                continue

            price_val = item.get("priceLimit") or item.get("possiblePriceLimit")
            price = f"до {price_val} ₽" if price_val else "Бюджет не указан"
            full_link = f"https://kwork.ru{item.get('id')}/view"

            print(f"[Kwork] Новый заказ: {title}")
            notify_windows("Kwork", title, price, full_link)
            await asyncio.sleep(2)
    except Exception as e:
        print(f"Ошибка Kwork: {e}")


# === ГЛАВНЫЙ ЦИКЛ ===
async def main():
    print("Автономный бот запущен! Слежу за Kwork и hh.ru...")
    async with httpx.AsyncClient() as client:
        while True:
            await check_hh(client)
            await check_kwork(client)
            await asyncio.sleep(CHECK_INTERVAL)


if __name__ == "__main__":
    asyncio.run(main())
