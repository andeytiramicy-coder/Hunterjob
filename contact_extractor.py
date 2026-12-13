import re
from urllib.parse import quote

EMAIL_RE = re.compile(r"[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,10}")
TG_LINK_RE = re.compile(r"(?:https?://)?(?:www\.)?(?:t\.me|telegram\.me|telegram\.dog)/([a-zA-Z0-9_]{3,32})", re.I)
TG_USER_RE = re.compile(r"(?:^|[\s(\[,:;])@([a-zA-Z][a-zA-Z0-9_]{3,31})")
WA_RE = re.compile(r"(?:https?://)?(?:wa\.me|api\.whatsapp\.com/send\?phone=|whatsapp\.com)/?([0-9+]{8,20})", re.I)

BAD_TG = {"share", "joinchat", "s", "iv", "proxy", "socks", "addstickers", "bot", "jobs"}
BAD_EMAIL_EXT = (".png", ".jpg", ".jpeg", ".gif", ".svg", ".webp", ".css", ".js")


def extract_direct_contacts(text: str, pitch_text: str = "") -> dict[str, str]:
    src = text or ""
    tg_handle = ""
    for m in TG_LINK_RE.findall(src) + TG_USER_RE.findall(src):
        cand = m.strip().lstrip("@")
        if cand.lower() not in BAD_TG and not cand.lower().endswith("bot"):
            tg_handle = cand
            break

    wa_num = ""
    for m in WA_RE.findall(src):
        digits = re.sub(r"[^0-9]", "", m)
        if len(digits) >= 10:
            wa_num = digits
            break

    email = ""
    for m in EMAIL_RE.findall(src):
        low = m.lower()
        if not any(low.endswith(ext) for ext in BAD_EMAIL_EXT) and "example." not in low and "noreply" not in low:
            email = low
            break

    encoded_pitch = quote((pitch_text or "Здравствуйте! Заинтересовал ваш проект.")[:800])
    tg_url = f"https://t.me{tg_handle}?text={encoded_pitch}" if tg_handle else ""
    wa_url = f"https://wa.me{wa_num}?text={encoded_pitch}" if wa_num else ""
    mailto_url = f"mailto:{email}?subject={quote('Отклик на вакансию / проект')}&body={encoded_pitch}" if email else ""

    return {
        "tg_handle": f"@{tg_handle}" if tg_handle else "",
        "tg_url": tg_url,
        "wa_url": wa_url,
        "email": email,
        "mailto_url": mailto_url,
    }
