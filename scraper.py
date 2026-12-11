import asyncio
import re
from urllib.parse import quote
from ai_advisor import build_tailored_pitch
from config import CHECK_INTERVAL, SEARCH_QUERIES
from database import add_job
from freelance_parsers import is_relevant, parse_fl_ru, parse_kwork, send_toast
from international_parsers import parse_all_international
from playwright.async_api import async_playwright


async def parse_hh(page):
    hh_domain = "https://hh.ru"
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
                await page.wait_for_timeout(2000)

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
                        await asyncio.sleep(0.3)
            except Exception as e:
                print(f"[HH Ошибка | {raw_q}]: {e}")
                break


async def parse_habr_career(page):
    try:
        hc_domain = "https://habr.com"
        await page.goto(
            f"{hc_domain}/vacancies?q=python&remote=true&type=all",
            wait_until="domcontentloaded",
            timeout=30000,
        )
        await page.wait_for_timeout(2500)

        cards = await page.locator(".vacancy-card").all()
        print(f"[Habr Career] Найдено вакансий: {len(cards)}")

        for card in cards:
            link_el = card.locator("a.vacancy-card__title-link").first
            if await link_el.count() == 0:
                continue

            href = (await link_el.get_attribute("href") or "").split("?")[0]
            m = re.search(r"/vacancies/(\d+)", href)
            if not m:
                continue

            title = (await link_el.inner_text()).strip()
            skills_el = card.locator(".vacancy-card__skills").first
            skills = (
                (await skills_el.inner_text()).strip()
                if await skills_el.count() > 0
                else ""
            )

            if not is_relevant(title, skills):
                continue

            sal_el = card.locator(".vacancy-card__salary").first
            salary = (
                (await sal_el.inner_text()).strip()
                if await sal_el.count() > 0
                else "ЗП не указана"
            )

            link = href if href.startswith("http") else f"{hc_domain}{href}"
            paste = build_tailored_pitch(title, skills)
            if add_job(
                f"hc_{m.group(1)}",
                "Habr Career",
                title,
                skills,
                salary,
                link,
                paste,
            ):
                print(f"[Habr Career] Новая вакансия: {title}")
                send_toast("Habr Career", title, salary, link, paste)
                await asyncio.sleep(0.4)
    except Exception as e:
        print(f"[Habr Career Ошибка]: {e}")


async def run_cycle():
    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=True)
        context = await browser.new_context(
            user_agent=(
                "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                "AppleWebKit/537.36 (KHTML, like Gecko) "
                "Chrome/131.0.0.0 Safari/537.36"
            )
        )
        page_hh = await context.new_page()
        page_kw = await context.new_page()
        page_fl = await context.new_page()
        page_hc = await context.new_page()

        try:
            await asyncio.gather(
                parse_hh(page_hh),
                parse_kwork(page_kw),
                parse_fl_ru(page_fl),
                parse_habr_career(page_hc),
                parse_all_international(),
                return_exceptions=True,
            )
        finally:
            await context.close()
            await browser.close()


async def parser_loop():
    while True:
        print("=== Старт параллельного цикла сканирования HunterJob ===")
        try:
            await run_cycle()
        except Exception as e:
            print(f"[Цикл Ошибка]: {e}")
        print(f"=== Цикл завершён. Пауза {CHECK_INTERVAL} сек. ===")
        await asyncio.sleep(CHECK_INTERVAL)


main_loop = parser_loop


if __name__ == "__main__":
    asyncio.run(parser_loop())
