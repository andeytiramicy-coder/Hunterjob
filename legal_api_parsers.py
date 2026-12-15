import ssl
import asyncio
import json
import re
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from html import unescape

from ai_advisor import build_tailored_pitch
from config import SEARCH_QUERIES
from database import add_job
from freelance_parsers import is_relevant, send_toast

_TAG_RE = re.compile(r"<[^>]+>")
UA_HEADER = {"User-Agent": "HunterJob/2.0 (Legal API & RSS Aggregator)", "Accept": "application/json, application/rss+xml, text/xml"}


def _clean_text(raw: str, limit: int = 420) -> str:
    txt = unescape(_TAG_RE.sub(" ", raw or ""))
    return re.sub(r"\s+", " ", txt).strip()[:limit]


def _get_url(url: str) -> str:
    req = urllib.request.Request(url, headers=UA_HEADER)
    with urllib.request.urlopen(req, timeout=20) as resp:
        return resp.read().decode("utf-8", errors="ignore")


async def parse_hh_official_api() -> int:
    added = 0
    for q in SEARCH_QUERIES[:6]:
        params = urllib.parse.urlencode({
            "text": q,
            "schedule": "remote",
            "per_page": 35,
            "order_by": "publication_time",
        })
        api_url = f"https://hh.ru?{params}"
        try:
            raw = await asyncio.to_thread(_get_url, api_url)
            items = json.loads(raw).get("items") or []
            for it in items:
                vid = str(it.get("id") or "")
                title = (it.get("name") or "").strip()
                emp = (it.get("employer") or {}).get("name") or ""
                full_title = f"{title} ({emp})" if emp else title
                snip = it.get("snippet") or {}
                desc = _clean_text(f"{snip.get('requirement') or ''} {snip.get('responsibility') or ''}")
                if not vid or not title or not is_relevant(title, desc):
                    continue
                sal = it.get("salary")
                if isinstance(sal, dict):
                    s_from, s_to, cur = sal.get("from"), sal.get("to"), sal.get("currency") or "RUR"
                    price = f"{s_from or ''}-{s_to or ''} {cur}".strip("-")
                else:
                    price = "По договорённости"
                link = (it.get("alternate_url") or f"https://hh.ru{vid}").strip()
                pitch = build_tailored_pitch(title, desc)
                if add_job(f"hh_{vid}", "HH.ru", full_title, desc, price, link, pitch):
                    added += 1
                    send_toast("HH.ru API", full_title, price, link, pitch)
                    await asyncio.sleep(0.25)
        except Exception as e:
            print(f"[HH API Ошибка | {q}]: {e}")
    return added


async def parse_rss_feeds() -> int:
    feeds = [
        ("FL.ru", "https://fl.ru"),
        ("Habr Freelance", "https://habr.com"),
    ]
    added = 0
    for source, feed_url in feeds:
        try:
            raw = await asyncio.to_thread(_get_url, feed_url)
            root = ET.fromstring(raw)
            for idx, item in enumerate(root.findall(".//item")[:50]):
                title = (item.findtext("title") or "").strip()
                link = (item.findtext("link") or "").strip()
                guid = (item.findtext("guid") or link or str(idx)).strip()[-40:]
                desc = _clean_text(item.findtext("description") or "")
                if not title or not link or not is_relevant(title, desc):
                    continue
                m_price = re.search(r"(\d[\d\s]{1,10}\s*(?:₽|руб\.?|USD|\$))", f"{title} {desc}", re.I)
                price = m_price.group(1).strip() if m_price else "Бюджет в заказе"
                pitch = build_tailored_pitch(title, desc)
                if add_job(f"rss_{abs(hash(guid))}", source, title, desc, price, link, pitch):
                    added += 1
                    send_toast(source, title, price, link, pitch)
                    await asyncio.sleep(0.25)
        except Exception as e:
            print(f"[RSS Ошибка | {source}]: {e}")
    return added


async def parse_all_legal_ru() -> int:
    c1 = await parse_hh_official_api()
    c2 = await parse_rss_feeds()
    print(f"[Legal RU API/RSS] Добавлено новых вакансий/заказов: {c1 + c2}")
    return c1 + c2
