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
RAW_SESSION = os.environ.get("SESSION_STRING")

SUMBER = -1002995882102
INVITE_HASH = "sNyJkqkda3o5MjQ0"
TUJUAN_1 = -1001761206921

client = TelegramClient(StringSession(RAW_SESSION.strip()), API_ID, API_HASH, sequential_updates=True)

REQ_LINK_TEXT = "Yang Mau Cuss Requestin [DISINI](https://t.me/+0S7aEJ6a3FZlYTY1)"
FOOTER = "\n\nSalam dari Vi@ @Colectionn_My"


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


def proses_teks_custom(teks: str) -> str:
    if not teks:
        return f"Update Baru 🎬\n\nYakinnn nih gada yg mau???\n\n{REQ_LINK_TEXT}{FOOTER}"

    # Ambil baris pertama non-kosong sebagai judul
    baris_awal = [b.strip() for b in teks.splitlines() if b.strip()]
    judul = baris_awal[0] if baris_awal else "Update Baru 🎬"

    # Hapus prefix tanda kurung, semua link/mention, dan baris Download via
    judul = re.sub(r"^\[[^\]]+\]\s*", "", judul)
    judul = re.sub(r"https?://\S+", "", judul)
    judul = re.sub(r"t\.me/\S+", "", judul)
    judul = re.sub(r"@\S+", "", judul)
    judul = re.sub(r"Download\s+via\s*:?.*", "", judul, flags=re.IGNORECASE)
    judul = re.sub(r"[_`~]", "", judul).strip()

    if not judul:
        judul = "Update Baru 🎬"

    # Tetap memakai frasa dari kamus aslimu (Series Update untuk season/episode,
    # dan "Yakinnn nih gada yg mau???" untuk film)
    if adalah_series(teks):
        status_block = "Series Update"
    else:
        status_block = "Yakinnn nih gada yg mau???"

    return f"{judul}\n\n{status_block}\n\n{REQ_LINK_TEXT}{FOOTER}"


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


async def main():
    print("--- MODE 1 TUJUAN AKTIF --- 🎀")
    try:
        await client.connect()
        if not await client.is_user_authorized():
            raise RuntimeError("SESSION_STRING tidak terotorisasi.")

        source_entity = await resolve_sumber(client)
        dest_1 = await client.get_entity(TUJUAN_1)

        markup = [Button.url("Channel Utama 💎", "https://t.me/colectionn_my")]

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

    except Exception as e:
        print(f"❌ Error: {e}")
        raise


if __name__ == "__main__":
    try:
        with client:
            client.loop.run_until_complete(main())
    except Exception:
        sys.exit(1)
