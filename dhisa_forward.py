import asyncio
import os
import re
import sys
from telethon import TelegramClient, Button
from telethon.sessions import StringSession
from telethon.tl.functions.messages import CheckChatInviteRequest

# --- DATA DARI GITHUB SECRETS ---
API_ID = int(os.environ.get("API_ID"))
API_HASH = os.environ.get("API_HASH")
RAW_SESSION = (os.environ.get("SESSION_STRING") or "").strip()
if not RAW_SESSION:
    raise RuntimeError("SESSION_STRING kosong atau belum diatur.")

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
    # 1. Hapus link HTML & Markdown (termasuk teks/labelnya)
    hasil = re.sub(r"<a\b[^>]*>.*?</a>", "", hasil, flags=re.IGNORECASE | re.DOTALL)
    hasil = re.sub(r"\[[^\]]*\]\([^)]*\)", "", hasil)
    hasil = re.sub(r"\[[^\]]*\]\[[^\]]*\]", "", hasil)

    # 2. Hapus URL, t.me, @mention, dan nama/domain naijaprey / najiaprey
    hasil = re.sub(r"\b(?:https?://|t\.me/|telegram\.me/|telegram\.dog/|www\.)\S+", "", hasil, flags=re.IGNORECASE)
    hasil = re.sub(r"@\S+", "", hasil)
    hasil = NAIJAPREY_RE.sub("", hasil)
    hasil = DOMAIN_RE.sub("", hasil)

    # 3. Hapus tulisan/label tautan seperti "Download via..."
    hasil = LINK_LABEL_RE.sub("", hasil)

    # 4. Rapikan sisa tanda baca/markdown mentah
    hasil = re.sub(r"[_`~*<>[\]]", "", hasil)
    hasil = re.sub(r"\s*[|•·\-–—:]+\s*$", "", hasil)
    hasil = re.sub(r"\s{2,}", " ", hasil)
    return hasil.strip()


def proses_teks_custom(teks: str) -> str:
    status_block = "Series Update" if adalah_series(teks) else "Yakinnn nih gada yg mau???"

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
            cap = proses_teks_custom(msg.text)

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
