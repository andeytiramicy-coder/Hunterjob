import ssl
import asyncio
import re
from ai_advisor import build_tailored_pitch
from config import KEYWORDS, STOP_WORDS
from database import add_job
import pyperclip
from winotify import Notification, audio


def is_relevant(title: str, extra_text: str = "") -> bool:
    title_low = title.lower()
    full_low = f"{title} {extra_text}".lower()
    if any(sw in full_low for sw in STOP_WORDS):
        return False
    return any(kw.lower() in title_low for kw in KEYWORDS)


def send_toast(source: str, title: str, price: str, link: str, paste: str):
    try:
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
    except Exception as e:
        print(f"[Toast Ошибка]: {e}")


async def parse_kwork(page):
    try:
        kw_domain = "https://kwork.ru"
        await page.goto(
            f"{kw_domain}/projects?c=11",
            wait_until="domcontentloaded",
            timeout=30000,
        )
        await page.wait_for_timeout(3000)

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
                await asyncio.sleep(0.5)
    except Exception as e:
        print(f"[Kwork Ошибка]: {e}")


async def parse_fl_ru(page):
    try:
        fl_domain = "https://www.fl.ru"
        await page.goto(
            f"{fl_domain}/projects/",
            wait_until="domcontentloaded",
            timeout=30000,
        )
        await page.wait_for_timeout(3000)

        links = await page.locator("a[href*='/projects/']").all()
        seen_ids = set()
        added_cnt = 0

        for link_el in links:
            href = (await link_el.get_attribute("href") or "").split("?")[0]
            m = re.search(r"/projects/(\d+)/", href)
            if not m:
                continue

            proj_id = m.group(1)
            if proj_id in seen_ids:
                continue
            seen_ids.add(proj_id)

            title = (await link_el.inner_text()).strip()
            if len(title) < 5:
                continue

            card = link_el.locator(
                "xpath=ancestor::div[contains(@class,'b-post') or contains(@class,'project')][1]"
            )
            full_text = (
                (await card.inner_text()).strip()
                if await card.count() > 0
                else title
            )
            if any(sw in full_text.lower() for sw in STOP_WORDS):
                continue

            if not is_relevant(title, full_text):
                continue

            price_match = re.search(
                r"(\d[\d\s]{1,10}\s*(?:₽|руб\.?|USD|\$))",
                full_text,
                re.IGNORECASE,
            )
            price = (
                price_match.group(1).strip()
                if price_match
                else "По договорённости"
            )

            lines = [
                ln.strip()
                for ln in full_text.splitlines()
                if ln.strip() and ln.strip() != title
            ]
            desc = "\n".join(lines)[:360]

            link = href if href.startswith("http") else f"{fl_domain}{href}"
            paste = build_tailored_pitch(title, desc)
            if add_job(f"fl_{proj_id}", "FL.ru", title, desc, price, link, paste):
                added_cnt += 1
                print(f"[FL.ru] Новый заказ: {title}")
                send_toast("FL.ru", title, price, link, paste)
                await asyncio.sleep(0.5)

        print(f"[FL.ru] Проверено проектов: {len(seen_ids)}, добавлено: {added_cnt}")
    except Exception as e:
        print(f"[FL.ru Ошибка]: {e}")
