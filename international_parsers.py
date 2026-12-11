import asyncio
import json
import random
import re
import urllib.error
import urllib.request
import xml.etree.ElementTree as ET
from html import unescape

from ai_advisor import build_tailored_pitch
from database import add_job
from freelance_parsers import is_relevant, send_toast

USER_AGENTS = [
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36",
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/130.0.0.0 Safari/537.36",
    "Mozilla/5.0 (X11; Linux x86_64; rv:132.0) Gecko/20100101 Firefox/132.0",
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:131.0) Gecko/20100101 Firefox/131.0",
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 14_7) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/18.0 Safari/605.1.15",
]

_HTML_TAG_RE = re.compile(r"<[^>]+>")
_SEM = asyncio.Semaphore(2)


def _clean_html(raw: str, limit: int = 360) -> str:
    txt = unescape(_HTML_TAG_RE.sub(" ", raw or ""))
    return re.sub(r"\s+", " ", txt).strip()[:limit]


def _fetch_sync(url: str, accept: str = "application/json,text/xml,*/*") -> str:
    req = urllib.request.Request(
        url,
        headers={
            "User-Agent": random.choice(USER_AGENTS),
            "Accept": accept,
            "Accept-Language": "en-US,en;q=0.9",
            "Cache-Control": "no-cache",
        },
    )
    with urllib.request.urlopen(req, timeout=22) as resp:
        return resp.read().decode("utf-8", errors="ignore")


async def _fetch_antibot(url: str, accept: str = "application/json,text/xml,*/*", retries: int = 3) -> str:
    async with _SEM:
        for attempt in range(1, retries + 1):
            await asyncio.sleep(random.uniform(1.1, 2.8))
            try:
                return await asyncio.to_thread(_fetch_sync, url, accept)
            except urllib.error.HTTPError as e:
                if e.code in (429, 503, 403) and attempt < retries:
                    await asyncio.sleep(2.5 * attempt + random.uniform(0.5, 2.0))
                    continue
                raise
            except Exception:
                if attempt < retries:
                    await asyncio.sleep(1.5 * attempt)
                    continue
                raise
    return ""


async def _save_foreign_job(jid: str, source: str, title: str, desc: str, price: str, link: str) -> bool:
    if not title or not link or not is_relevant(title, desc):
        return False
    paste = build_tailored_pitch(title, desc)
    if add_job(jid, source, title, desc, price, link, paste):
        print(f"[{source}] Новая зарубежная вакансия: {title}")
        send_toast(source, title, price, link, paste)
        await asyncio.sleep(0.35)
        return True
    return False


async def parse_remoteok() -> int:
    added = 0
    try:
        raw = await _fetch_antibot("https://remoteok.com", "application/json")
        data = json.loads(raw)
        for item in data[1:60]:
            if not isinstance(item, dict):
                continue
            jid = f"rok_{item.get('id') or item.get('slug')}"
            title = (item.get("position") or "").strip()
            comp = (item.get("company") or "").strip()
            full_title = f"{title} ({comp})" if comp else title
            tags = ", ".join(item.get("tags") or [])
            desc = _clean_html(f"{tags}. {item.get('description') or ''}")
            s_min, s_max = item.get("salary_min"), item.get("salary_max")
            price = f"${s_min}-${s_max}/yr" if s_min and s_max else "Remote USD"
            link = (item.get("url") or "").strip()
            if link and not link.startswith("http"):
                link = f"https://remoteok.com{link}"
            if await _save_foreign_job(jid, "RemoteOK", full_title, desc, price, link):
                added += 1
    except Exception as e:
        print(f"[RemoteOK Ошибка]: {e}")
    return added


async def parse_remotive() -> int:
    added = 0
    try:
        raw = await _fetch_antibot("https://remotive.com", "application/json")
        jobs = json.loads(raw).get("jobs") or []
        for item in jobs[:60]:
            jid = f"rem_{item.get('id')}"
            title = (item.get("title") or "").strip()
            comp = (item.get("company_name") or "").strip()
            full_title = f"{title} ({comp})" if comp else title
            desc = _clean_html(item.get("description") or "")
            price = (item.get("salary") or "").strip() or "Remote USD"
            link = (item.get("url") or "").strip()
            if await _save_foreign_job(jid, "Remotive", full_title, desc, price, link):
                added += 1
    except Exception as e:
        print(f"[Remotive Ошибка]: {e}")
    return added


async def parse_arbeitnow() -> int:
    added = 0
    try:
        raw = await _fetch_antibot("https://arbeitnow.com", "application/json")
        jobs = json.loads(raw).get("data") or []
        for item in jobs[:60]:
            slug = str(item.get("slug") or "")[:48]
            title = (item.get("title") or "").strip()
            comp = (item.get("company_name") or "").strip()
            full_title = f"{title} ({comp})" if comp else title
            tags = ", ".join(item.get("tags") or [])
            desc = _clean_html(f"{tags}. {item.get('description') or ''}")
            link = (item.get("url") or "").strip()
            if await _save_foreign_job(f"arb_{slug}", "Arbeitnow", full_title, desc, "EU / Remote", link):
                added += 1
    except Exception as e:
        print(f"[Arbeitnow Ошибка]: {e}")
    return added


async def parse_weworkremotely() -> int:
    added = 0
    try:
        raw = await _fetch_antibot("https://weworkremotely.com", "application/rss+xml,text/xml")
        root = ET.fromstring(raw)
        for idx, item in enumerate(root.findall(".//item")[:60]):
            title = (item.findtext("title") or "").strip()
            link = (item.findtext("link") or "").strip()
            guid = (item.findtext("guid") or link or str(idx)).strip()[-40:]
            desc = _clean_html(item.findtext("description") or "")
            if await _save_foreign_job(f"wwr_{abs(hash(guid))}", "WeWorkRemotely", title, desc, "Remote USD", link):
                added += 1
    except Exception as e:
        print(f"[WeWorkRemotely Ошибка]: {e}")
    return added


async def parse_all_international() -> int:
    total = 0
    for fn in (parse_remoteok, parse_remotive, parse_arbeitnow, parse_weworkremotely):
        total += await fn()
    print(f"[International] Добавлено зарубежных вакансий: {total}")
    return total
