import json
import os
import re

from pyrogram import filters

from config import ADMIN_ID


SETWELCOME_MODE = False
WELCOME_MESSAGES = []

MESSAGE_LINK = re.compile(
    r"(?<![\w.])(?:https?://)?(?:www\.)?(?:t\.me|telegram\.me)/"
    r"(?:c/(?P<channel_id>\d+)/(?:\d+/)?(?P<private_message_id>\d+)"
    r"|(?P<username>[A-Za-z0-9_]{5,32})/(?:\d+/)?(?P<public_message_id>\d+))"
    r"(?:[?#][^\s]*)?",
    re.IGNORECASE
)


def _extract_message_refs(text):
    references = []

    for match in MESSAGE_LINK.finditer(text):
        channel_id = match.group("channel_id")

        if channel_id:
            chat_id = -int(f"100{channel_id}")
            message_id = int(match.group("private_message_id"))
        else:
            chat_id = f"@{match.group('username').lower()}"
            message_id = int(match.group("public_message_id"))

        reference = {
            "chat_id": chat_id,
            "message_id": message_id
        }

        if reference not in references:
            references.append(reference)

    return references


def load_setwelcome_handler(app):

    @app.on_message(
        filters.command("setwelcome") &
        filters.user(ADMIN_ID)
    )
    async def setwelcome_command(client, message):
        global SETWELCOME_MODE
        global WELCOME_MESSAGES

        SETWELCOME_MODE = True
        WELCOME_MESSAGES = []

        os.makedirs("data", exist_ok=True)

        await message.reply_text(
            "Send one or more post links from the source channel. "
            "You can send several links in one message or send them one by one. "
            "When finished, send /done."
        )

    @app.on_message(
        filters.command("done") &
        filters.user(ADMIN_ID)
    )
    async def done_command(client, message):
        global SETWELCOME_MODE

        if not SETWELCOME_MODE:
            return await message.reply_text("No active setup.")

        if not WELCOME_MESSAGES:
            return await message.reply_text(
                "No message links saved yet. Send the links first, then /done."
            )

        try:
            os.makedirs("data", exist_ok=True)

            with open("data/welcome.json", "w", encoding="utf-8") as welcome_file:
                json.dump(WELCOME_MESSAGES, welcome_file, indent=4)

            SETWELCOME_MODE = False

            await message.reply_text(
                f"Welcome messages saved ✅\n\nMessages: {len(WELCOME_MESSAGES)}"
            )

        except Exception as error:
            print(f"SAVE ERROR: {error}")
            await message.reply_text(
                "Could not save the welcome messages. Check the bot logs and try /done again."
            )

    @app.on_message(filters.user(ADMIN_ID))
    async def save_welcome_links(client, message):
        if not SETWELCOME_MODE:
            return

        text = message.text or message.caption or ""

        if text.startswith("/"):
            return

        references = _extract_message_refs(text)

        if not references:
            return await message.reply_text(
                "I couldn't find a supported Telegram post link. "
                "Example: https://t.me/c/3943746088/51"
            )

        added_count = 0

        for reference in references:
            if reference not in WELCOME_MESSAGES:
                WELCOME_MESSAGES.append(reference)
                added_count += 1

        if added_count:
            await message.reply_text(
                f"Added {added_count} message link(s) ✅\n"
                f"Total: {len(WELCOME_MESSAGES)}"
            )
        else:
            await message.reply_text("Those message links are already saved.")
