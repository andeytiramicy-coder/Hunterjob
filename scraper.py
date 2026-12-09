import asyncio
import re
from urllib.parse import quote
from ai_advisor import build_tailored_pitch
from config import (
    CHECK_INTERVAL,
    FREELANCE_PASTE,
    HH_RESUME_PASTE,
    KEYWORDS,
    STOP_WORDS,
    TG_CHANNELS,
)
from database import add_job
from playwright.async_api import async_playwright
import pyperclip
from winotify import Notification, audio


def is_relevant(title: str, extra_text: str = "") -> bool:
    title_low = title.lower()
    full_low = f"{title} {extra_text}".lower()
    if any(sw in full_low for sw in STOP_WORDS):
        return False
    return any(kw.lower() in title_low for kw in KEYWORDS)


def send_toast(source: str, title: str, price: str, link: str, paste: str):
    pyperclip.copy(paste)
    toast = Notification(
        app_id="HunterJob",
        title=f"{source} | {price}",
        msg=f"{title}\n(Отклик скопирован в буфер!)",
        duration="long",
    )
    toast.set_audio(audio.Default, loop=False)
    toast.add_actions(label="Открыть", launch=link)
    toast.show()


async def parse_hh(page):
    from config import SEARCH_QUERIES
    hh_domain = "https://" + "hh.ru"
    for raw_q in SEARCH_QUERIES:
        query = quote(raw_q)
        for page_idx in range(3):
            try:
                hh_url = (
                    f"{hh_domain}/search/vacancy?text={query}"
                    "&area=113&schedule=remote"
                    "&experience=noExperience&experience=between1And3"
                    f"&items_on_page=100&page={page_idx}"
                    "&order_by=publication_time"
                )
                await page.goto(hh_url, wait_until="domcontentloaded", timeout=30000)
                await page.wait_for_timeout(2500)

                cards = await page.locator("[data-qa='vacancy-serp__vacancy']").all()
                print(f"[HH | {raw_q} | стр.{page_idx + 1}] Найдено карточек: {len(cards)}")
                if not cards:
                    break

                for card in cards:
                    link_el = card.locator("a[data-qa='serp-item__title']").first
                    if await link_el.count() == 0:
                        continue

                    href = (await link_el.get_attribute("href") or "").split("?")[0]
                    m = re.search(r"/vacancy/(\d+)", href)
                    if not m:
                        continue

                    title = (await link_el.inner_text()).strip()
                    sal_el = card.locator(
                        "[data-qa='vacancy-serp__vacancy-compensation']"
                    ).first
                    salary = (
                        (await sal_el.inner_text()).strip()
                        if await sal_el.count() > 0
                        else "ЗП не указана"
                    )

                    resp_el = card.locator(
                        "[data-qa='vacancy-serp__vacancy_snippet_responsibility']"
                    ).first
                    req_el = card.locator(
                        "[data-qa='vacancy-serp__vacancy_snippet_requirement']"
                    ).first
                    resp = (
                        (await resp_el.inner_text()).strip()
                        if await resp_el.count() > 0
                        else ""
                    )
                    req = (
                        (await req_el.inner_text()).strip()
                        if await req_el.count() > 0
                        else ""
                    )
                    desc = "\n".join(filter(None, [resp, req]))

                    if not is_relevant(title, desc):
                        continue

                    link = href if href.startswith("http") else f"{hh_domain}{href}"
                    tailored = build_tailored_pitch(title, desc)
                    if add_job(
                        f"hh_{m.group(1)}",
                        "HH.ru",
                        title,
                        desc,
                        salary,
                        link,
                        tailored,
                    ):
                        print(f"[HH] Подходящая: {title}")
                        send_toast("HH.ru", title, salary, link, tailored)
                        await asyncio.sleep(0.5)
            except Exception as e:
                print(f"[HH Ошибка | {raw_q}]: {e}")
                break


async def parse_kwork(page):
    try:
        kw_domain = "https://" + "kwork.ru"
        await page.goto(
            f"{kw_domain}/projects?c=11",
            wait_until="domcontentloaded",
            timeout=30000,
        )
        await page.wait_for_timeout(4000)

        cards = await page.locator(".want-card, .card__content").all()
        print(f"[Kwork] Найдено проектов в IT: {len(cards)}")

        for card in cards:
            link_el = card.locator("a[href*='/projects/']").first
            if await link_el.count() == 0:
                continue

            href = (await link_el.get_attribute("href") or "").split("?")[0]
            m = re.search(r"/projects/(\d+)", href)
            if not m:
                continue

            title = (await link_el.inner_text()).strip()
            full_text = (await card.inner_text()).strip()
            if any(sw in full_text.lower() for sw in STOP_WORDS):
                continue

            desc_el = card.locator(".wants-card__description-text").first
            desc = (
                (await desc_el.inner_text()).strip()[:350]
                if await desc_el.count() > 0
                else ""
            )

            price_el = card.locator(
                ".wants-card__header-price, .wants-card__price"
            ).first
            price = (
                (await price_el.inner_text()).strip().replace("\n", " ")
                if await price_el.count() > 0
                else "Бюджет в заказе"
            )

            link = href if href.startswith("http") else f"{kw_domain}{href}"
            paste = build_tailored_pitch(title, desc)
            if add_job(
                f"kw_{m.group(1)}", "Kwork", title, desc, price, link, paste
            ):
                print(f"[Kwork] Новый заказ: {title}")
                send_toast("Kwork", title, price, link, paste)
                await asyncio.sleep(1)
    except Exception as e:
        print(f"[Kwork Ошибка]: {e}")


def extract_tg_contact(raw_text: str, channel: str) -> str:
    ignore = {channel.lower(), "bot", "admin", "support", "manager"}
    for m in re.finditer(r"@([a-zA-Z][a-zA-Z0-9_]{3,31})", raw_text):
        uname = m.group(1)
        low = uname.lower()
        if low not in ignore and not low.endswith("bot"):
            return uname
    return ""


async def parse_telegram(page):
    tg_domain = "https://" + "t.me"
    for ch in TG_CHANNELS:
        try:
            tg_url = f"{tg_domain}/s/{ch}"
            await page.goto(
                tg_url, wait_until="domcontentloaded", timeout=25000
            )
            await page.wait_for_timeout(2000)

            posts = await page.locator(".tgme_widget_message").all()
            for post in posts[-15:]:
                post_id = await post.get_attribute("data-post") or ""
                if not post_id:
                    continue

                text_el = post.locator(".tgme_widget_message_text").first
                if await text_el.count() == 0:
                    continue

                raw_text = (await text_el.inner_text()).strip()
                if not raw_text:
                    continue

                lines = [
                    l.strip() for l in raw_text.splitlines() if l.strip()
                ]
                title = lines[0][:90] if lines else f"Пост из @{ch}"
                desc = "\n".join(lines[1:])[:360]

                if not is_relevant(raw_text[:160], raw_text):
                    continue

                contact = extract_tg_contact(raw_text, ch)
                job_id = f"tg_{post_id.replace('/', '_')}"
                link = f"{tg_domain}/{contact}" if contact else f"{tg_domain}/{post_id}"
                badge = f"@{contact} | @{ch}" if contact else f"@{ch}"
                paste = build_tailored_pitch(title, raw_text)
                if contact:
                    paste = f"Контакт заказчика: @{contact}\n" + paste

                if add_job(
                    job_id, "Telegram", title, desc, badge, link, paste
                ):
                    print(f"[TG] Новый заказ ({badge}): {title}")
                    send_toast("Telegram", title, badge, link, paste)
                    await asyncio.sleep(1)
        except Exception as e:
            print(f"[TG @{ch} Ошибка]: {e}")


async def parse_habr_freelance(page):
    try:
        hf_domain = "https://" + "https://habr.com"
        await page.goto(
            f"{hf_domain}/tasks?categories=development_backend,development_bots,development_parsers,development_scripts,development_other",
            wait_until="domcontentloaded",
            timeout=30000,
        )
        await page.wait_for_timeout(3000)

        cards = await page.locator("article.task, .content-list__item").all()
        print(f"[Habr Freelance] Найдено задач: {len(cards)}")

        for card in cards:
            link_el = card.locator(".task__title a, a[href*='/tasks/']").first
            if await link_el.count() == 0:
                continue

            href = (await link_el.get_attribute("href") or "").split("?")[0]
            m = re.search(r"/tasks/(\d+)", href)
            if not m:
                continue

            title = (await link_el.inner_text()).strip()
            full_text = (await card.inner_text()).strip()
            if not is_relevant(title, full_text):
                continue

            price_el = card.locator(".task__price, .count").first
            price = (
                (await price_el.inner_text()).strip().replace("\n", " ")
                if await price_el.count() > 0
                else "Договорная"
            )
            tags = [t.strip() for t in await card.locator(".tags__item_link").all_inner_texts()]
            desc = ("Теги: " + ", ".join(tags) + "\n" if tags else "") + full_text[:320]

            link = href if href.startswith("http") else f"{hf_domain}{href}"
            paste = build_tailored_pitch(title, desc)
            if add_job(
                f"hf_{m.group(1)}", "Habr", title, desc, price, link, paste
            ):
                print(f"[Habr Freelance] Новый заказ: {title}")
                send_toast("Habr Фриланс", title, price, link, paste)
                await asyncio.sleep(0.5)
    except Exception as e:
        print(f"[Habr Freelance Ошибка]: {e}")


async def parse_habr_career(page):
    try:
        hc_domain = "https://" + "https://habr.com"
        await page.goto(
            f"{hc_domain}/vacancies?q=Python&remote=true&type=all",
            wait_until="domcontentloaded",
            timeout=30000,
        )
        await page.wait_for_timeout(3000)

        cards = await page.locator(".vacancy-card").all()
        print(f"[Habr Career] Найдено вакансий: {len(cards)}")

        for card in cards:
            link_el = card.locator(".vacancy-card__title-link, a[href*='/vacancies/']").first
            if await link_el.count() == 0:
                continue

            href = (await link_el.get_attribute("href") or "").split("?")[0]
            m = re.search(r"/vacancies/(\d+)", href)
            if not m:
                continue

            title = (await link_el.inner_text()).strip()
            full_text = (await card.inner_text()).strip()
            if not is_relevant(title, full_text):
                continue

            sal_el = card.locator(".vacancy-card__salary").first
            salary = (
                (await sal_el.inner_text()).strip()
                if await sal_el.count() > 0
                else "ЗП не указана"
            )
            skills_el = card.locator(".vacancy-card__skills").first
            skills = (
                (await skills_el.inner_text()).strip()
                if await skills_el.count() > 0
                else ""
            )
            desc = skills[:350] if skills else full_text[:350]

            link = href if href.startswith("http") else f"{hc_domain}{href}"
            paste = build_tailored_pitch(title, desc)
            if add_job(
                f"hc_{m.group(1)}", "Habr", title, desc, salary, link, paste
            ):
                print(f"[Habr Career] Подходящая: {title}")
                send_toast("Habr Карьера", title, salary, link, paste)
                await asyncio.sleep(0.5)
    except Exception as e:
        print(f"[Habr Career Ошибка]: {e}")


async def parser_loop():
    print("[HunterJob] Запускаю фоновый парсер...")
    async with async_playwright() as p:
        browser = await p.chromium.launch(
            headless=True,
            args=["--disable-blink-features=AutomationControlled"],
        )
        context = await browser.new_context(
            user_agent=(
                "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
                " (KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36"
            ),
            locale="ru-RU",
        )
        page = await context.new_page()

        while True:
            await parse_hh(page)
            await parse_kwork(page)
            await parse_habr_freelance(page)
            await parse_habr_career(page)
            await parse_telegram(page)
            await asyncio.sleep(CHECK_INTERVAL)
