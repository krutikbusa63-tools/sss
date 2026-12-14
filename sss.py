
import os
import asyncio
from pathlib import Path
from telethon import TelegramClient
from telethon.errors import FloodWaitError

# Telegram API credentials
API_ID = int(input("Enter API ID: "))
API_HASH = input("Enter API HASH: ")
PHONE = input("Enter phone number with country code: ")

SESSION = "my_telegram_session"
DOWNLOAD_DIR = Path("downloads")
DOWNLOAD_DIR.mkdir(exist_ok=True)

client = TelegramClient(SESSION, API_ID, API_HASH)


async def main():
    await client.start(phone=PHONE)

    print("\n[+] Telegram login successful!")

    channel_input = input(
        "\nEnter accessible channel username or ID: "
    )

    try:
        entity = await client.get_entity(channel_input)
    except Exception as error:
        print("[!] Channel access error:", error)
        return

    # Respect Telegram protected-content settings
    if getattr(entity, "noforwards", False):
        print("[!] This channel has protected content.")
        print("[!] Backup skipped. Protection will not be bypassed.")
        return

    print("\n[+] Channel:", getattr(entity, "title", "Channel"))
    print("[+] Starting permitted-content backup...\n")

    total = 0
    successful = 0
    skipped = 0
    failed = 0

    async for message in client.iter_messages(
        entity,
        reverse=True
    ):
        total += 1

        try:
            # Skip individually protected messages
            if getattr(message, "noforwards", False):
                skipped += 1
                continue

            text = message.message or ""
            entities = message.entities or []

            if message.media:
                file_path = await client.download_media(
                    message,
                    file=str(DOWNLOAD_DIR) + "/"
                )

                if file_path and os.path.isfile(file_path):
                    caption = text if len(text) <= 1024 else ""

                    await client.send_file(
                        "me",
                        file_path,
                        caption=caption,
                        formatting_entities=(
                            entities if caption else None
                        ),
                        parse_mode=None
                    )

                    if text and not caption:
                        await client.send_message(
                            "me",
                            text,
                            formatting_entities=entities,
                            parse_mode=None
                        )

                    successful += 1

                else:
                    failed += 1

            elif text.strip():
                await client.send_message(
                    "me",
                    text,
                    formatting_entities=entities,
                    parse_mode=None
                )
                successful += 1

            else:
                skipped += 1

            print(
                f"[BACKUP] {total} | "
                f"Success: {successful} | "
                f"Skipped: {skipped} | "
                f"Failed: {failed}"
            )

        except FloodWaitError as error:
            print(f"[WAIT] Telegram requested {error.seconds}s wait.")
            await asyncio.sleep(error.seconds)

        except Exception as error:
            failed += 1
            print(f"[ERROR] Message {message.id}: {error}")

    print("\n========== BACKUP REPORT ==========")
    print("Total messages:", total)
    print("Successful:", successful)
    print("Skipped:", skipped)
    print("Failed:", failed)
    print("===================================")


with client:
    client.loop.run_until_complete(main())
