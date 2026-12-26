import asyncio
import os
import re
import sys

import requests
from telethon import Button, TelegramClient
from telethon.sessions import StringSession
from telethon.tl.functions.messages import CheckChatInviteRequest

# --- DATA DARI GITHUB SECRETS ---
API_ID = int(os.environ.get("API_ID"))
API_HASH = os.environ.get("API_HASH")
RAW_SESSION = (os.environ.get("SESSION_STRING") or "").strip()
if not RAW_SESSION:
    raise RuntimeError("SESSION_STRING kosong atau belum diatur.")

TMDB_KEY = (os.environ.get("TMDB_KEY") or "").strip()
RAW_GROQ_KEYS = (
    os.environ.get("GROQ_KEYS")
    or os.environ.get("GROQ_API_KEYS")
    or os.environ.get("GROQ_API_KEY")
    or ""
).strip()
GROQ_KEYS = [k.strip() for k in RAW_GROQ_KEYS.split(",") if k.strip()]

LOOP_MODE = os.environ.get("LOOP_MODE", "1").strip().lower() in {"1", "true", "yes", "on"}
LOOP_INTERVAL_SECONDS = int(os.environ.get("LOOP_INTERVAL_SECONDS", "1800"))

SUMBER = -1002995882102
INVITE_HASH = "sNyJkqkda3o5MjQ0"
TUJUAN_1 = -1001761206921

client = TelegramClient(StringSession(RAW_SESSION), API_ID, API_HASH, sequential_updates=True)

REQ_LINK_TEXT = "Yang Mau Cuss Requestin [DISINI](https://t.me/+POHLfOE4y6g3MDll)"
FOOTER = "\n\nSalam dari Viaa @Colectionn_My"

LINK_LABEL_RE = re.compile(
    r"\b(?:download|watch|stream|mirror|source|link|via)\s*(?:via|from|at|on)?\s*:?.*$",
    flags=re.IGNORECASE,
)
DOMAIN_RE = re.compile(
    r"\b[a-z0-9-]+(?:\.[a-z0-9-]+)+\.(?:com|net|org|io|tv|me|xyz|site|info|co|gg|to|cc|app|live|pro|online|store|club)(?:/\S*)?\b",
    flags=re.IGNORECASE,
)
NAIJAPREY_RE = re.compile(
    r"\bn\s*a\s*[ij]\s*a\s*p\s*r\s*e\s*y(?:\s*[\.\-_|/]\s*\S*)?\b",
    flags=re.IGNORECASE,
)
COMPLETE_RE = re.compile(
    r"[\(\[]?\bcomplete\b[\)\]]?",
    flags=re.IGNORECASE,
)
YEAR_BRACKET_RE = re.compile(r"[\(\[]\s*((?:19|20)\d{2})\s*[\)\]]")
YEAR_TRAILING_RE = re.compile(r"(?:^|[\s\-–—|.,])((?:19|20)\d{2})(?:\s*\([^)]*\))*\s*$")

_groq_idx = 0
_tmdb_cache: dict[tuple[str, str], str] = {}


def normalisasi_complete(teks: str) -> str:
    if not teks:
        return ""
    return COMPLETE_RE.sub("(TAMAT)", teks)


def adalah_series(teks: str) -> bool:
    if not teks:
        return False
    pola = [
        r"New TV Show Added",
        r"New Episode Released",
        r"\bSeason\s*\d+",
        r"\bS\d+\s*[•\-x]?\s*E\d+",
        r"\bEpisode\s*\d+",
        r"\bE\d+\b",
    ]
    return any(re.search(p, teks, flags=re.IGNORECASE) for p in pola)


def bersihkan_teks_dan_link(teks: str) -> str:
    if not teks:
        return ""

    hasil = teks
    hasil = re.sub(r"<a\b[^>]*>.*?</a>", "", hasil, flags=re.IGNORECASE | re.DOTALL)
    hasil = re.sub(r"\[[^\]]*\]\([^)]*\)", "", hasil)
    hasil = re.sub(r"\[[^\]]*\]\[[^\]]*\]", "", hasil)
    hasil = re.sub(r"\b(?:https?://|t\.me/|telegram\.me/|telegram\.dog/|www\.)\S+", "", hasil, flags=re.IGNORECASE)
    hasil = re.sub(r"@\S+", "", hasil)
    hasil = NAIJAPREY_RE.sub("", hasil)
    hasil = DOMAIN_RE.sub("", hasil)
    hasil = LINK_LABEL_RE.sub("", hasil)
    hasil = re.sub(r"[_`~*<>[\]]", "", hasil)
    hasil = re.sub(r"\s*[|•·\-–—:]+\s*$", "", hasil)
    hasil = re.sub(r"\s{2,}", " ", hasil)
    return hasil.strip()


def ekstrak_judul_dan_tahun(judul_bersih: str) -> tuple[str, str]:
    teks = (judul_bersih or "").strip()
    if not teks:
        return "", ""

    tahun = ""
    m_bracket = YEAR_BRACKET_RE.search(teks)
    if m_bracket:
        tahun = m_bracket.group(1)
        judul_query = YEAR_BRACKET_RE.sub(" ", teks)
    else:
        m_trailing = YEAR_TRAILING_RE.search(teks)
        if m_trailing:
            tahun = m_trailing.group(1)
            judul_query = teks[: m_trailing.start(1)]
        else:
            judul_query = teks

    judul_query = re.sub(r"\s*\([^)]*\)\s*$", "", judul_query)
    judul_query = re.sub(r"\s{2,}", " ", judul_query).strip(" -–—|.,")
    return (judul_query or teks).strip(), tahun


def pilih_kandidat_tmdb(results: list[dict], tahun: str) -> dict | None:
    if not results:
        return None
    if not tahun:
        return results[0]

    for item in results:
        release_date = (item.get("release_date") or "").strip()
        if release_date.startswith(tahun):
            return item
    return results[0]


def terjemahkan_groq_sync(teks: str) -> str:
    teks = (teks or "").strip()
    if not teks or not GROQ_KEYS:
        return ""

    global _groq_idx
    for _ in range(len(GROQ_KEYS)):
        key = GROQ_KEYS[_groq_idx % len(GROQ_KEYS)]
        _groq_idx += 1
        try:
            resp = requests.post(
                "https://api.groq.com/openai/v1/chat/completions",
                headers={
                    "Authorization": f"Bearer {key}",
                    "Content-Type": "application/json",
                },
                json={
                    "model": "llama-3.1-8b-instant",
                    "temperature": 0.2,
                    "messages": [
                        {
                            "role": "system",
                            "content": (
                                "Terjemahkan sinopsis film berikut ke Bahasa Indonesia yang "
                                "natural, ringkas, dan akurat. Output hanya teks terjemahan saja."
                            ),
                        },
                        {"role": "user", "content": teks},
                    ],
                },
                timeout=20,
            )
            if resp.status_code == 200:
                data = resp.json()
                hasil = (
                    data.get("choices", [{}])[0]
                    .get("message", {})
                    .get("content", "")
                    .strip()
                )
                if hasil:
                    return re.sub(r"[_`*~]", "", hasil).strip()
        except Exception as e:
            print(f"⚠️ Groq translate gagal: {e}")
    return ""


def ambil_sinopsis_tmdb_sync(judul_bersih: str) -> str:
    if not TMDB_KEY:
        return ""

    judul_query, tahun = ekstrak_judul_dan_tahun(judul_bersih)
    cache_key = (judul_query.lower(), tahun)
    if cache_key in _tmdb_cache:
        return _tmdb_cache[cache_key]

    sinopsis = ""
    try:
        params = {
            "api_key": TMDB_KEY,
            "query": judul_query,
            "language": "id-ID",
        }
        if tahun:
            params["year"] = tahun

        resp = requests.get("https://api.themoviedb.org/3/search/movie", params=params, timeout=15)
        resp.raise_for_status()
        results = resp.json().get("results") or []

        if not results and tahun:
            params.pop("year", None)
            resp = requests.get("https://api.themoviedb.org/3/search/movie", params=params, timeout=15)
            resp.raise_for_status()
            results = resp.json().get("results") or []

        kandidat = pilih_kandidat_tmdb(results, tahun)
        if kandidat:
            movie_id = kandidat["id"]
            detail_id = requests.get(
                f"https://api.themoviedb.org/3/movie/{movie_id}",
                params={"api_key": TMDB_KEY, "language": "id-ID"},
                timeout=15,
            ).json()
            sinopsis = (detail_id.get("overview") or "").strip()

            if not sinopsis:
                detail_en = requests.get(
                    f"https://api.themoviedb.org/3/movie/{movie_id}",
                    params={"api_key": TMDB_KEY, "language": "en-US"},
                    timeout=15,
                ).json()
                en_overview = (detail_en.get("overview") or "").strip()
                if en_overview:
                    sinopsis = terjemahkan_groq_sync(en_overview)
    except Exception as e:
        print(f"⚠️ TMDb error untuk '{judul_bersih}': {e}")

    sinopsis = re.sub(r"[_`*~]", "", sinopsis).strip()
    if len(sinopsis) > 420:
        sinopsis = sinopsis[:417].rstrip() + "..."

    _tmdb_cache[cache_key] = sinopsis
    return sinopsis


async def proses_teks_custom(teks: str) -> str:
    is_series = adalah_series(teks)
    status_block = "Series Update" if is_series else "Yakinnn nih gada yg mau???"

    if not teks:
        return f"Update Baru 🎬\n\n{status_block}\n\n{REQ_LINK_TEXT}{FOOTER}"

    judul = "Update Baru 🎬"
    for baris in teks.splitlines():
        baris_bersih = re.sub(r"^\[[^\]]+\]\s*", "", baris.strip())
        baris_bersih = bersihkan_teks_dan_link(baris_bersih)
        baris_bersih = normalisasi_complete(baris_bersih)
        if baris_bersih:
            judul = baris_bersih
            break

    if is_series:
        hasil = f"{judul}\n\n{status_block}\n\n{REQ_LINK_TEXT}{FOOTER}"
        return normalisasi_complete(hasil)

    sinopsis = await asyncio.to_thread(ambil_sinopsis_tmdb_sync, judul)
    if sinopsis:
        hasil = f"{judul}\n\n{sinopsis}\n\n{status_block}\n\n{REQ_LINK_TEXT}{FOOTER}"
    else:
        hasil = f"{judul}\n\n{status_block}\n\n{REQ_LINK_TEXT}{FOOTER}"
    return normalisasi_complete(hasil)


async def resolve_sumber(tg_client: TelegramClient):
    async for _ in tg_client.iter_dialogs():
        pass

    try:
        return await tg_client.get_entity(SUMBER)
    except Exception:
        pass

    invite_info = await tg_client(CheckChatInviteRequest(hash=INVITE_HASH))
    chat = getattr(invite_info, "chat", None)
    if chat is not None:
        return await tg_client.get_entity(chat)

    raise RuntimeError(f"Entity SUMBER ({SUMBER}) tidak ditemukan dari dialog maupun invite.")


async def jalankan_sekali(source_entity, dest_1, markup):
    last_id = 0
    if os.path.exists("last_id.txt"):
        with open("last_id.txt", "r") as f:
            c = f.read().strip()
            if c:
                last_id = int(c)

    async for msg in client.iter_messages(source_entity, min_id=last_id, limit=None, reverse=True):
        if msg.action or not msg.media:
            continue

        try:
            cap = await proses_teks_custom(msg.text)

            await client.send_message(dest_1, cap, file=msg.media, buttons=markup, parse_mode="md")
            print(f"✅ Berhasil Kirim ID {msg.id} ke Tujuan 1")

            last_id = msg.id
            with open("last_id.txt", "w") as f:
                f.write(str(last_id))

            await asyncio.sleep(5)

        except Exception as e:
            print(f"⚠️ Gagal di ID {msg.id}: {e}")


async def main():
    print("--- MODE 1 TUJUAN AKTIF --- 🎀")
    try:
        await client.connect()
        if not await client.is_user_authorized():
            raise RuntimeError("SESSION_STRING tidak terotorisasi.")

        source_entity = await resolve_sumber(client)
        dest_1 = await client.get_entity(TUJUAN_1)
        markup = [Button.url("Channel Utama 💎", "https://t.me/colectionn_my")]

        while True:
            await jalankan_sekali(source_entity, dest_1, markup)
            if not LOOP_MODE:
                break
            print(f"⏳ Menunggu {LOOP_INTERVAL_SECONDS} detik (30 menit) sebelum cek ulang...")
            await asyncio.sleep(LOOP_INTERVAL_SECONDS)

    except Exception as e:
        print(f"❌ Error: {e}")
        raise


if __name__ == "__main__":
    try:
        with client:
            client.loop.run_until_complete(main())
    except Exception:
        sys.exit(1)
