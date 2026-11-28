import json
import logging
import os
import time
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

from config import BOT_TOKEN, TARGET_CHANNEL_ID


logger = logging.getLogger(__name__)
API_BASE = f"https://api.telegram.org/bot{BOT_TOKEN}"
WELCOME_PATH = os.path.join("data", "welcome.json")
OFFSET_PATH = os.path.join("data", "join_request_update_offset.json")
LONG_POLL_SECONDS = 50


def _call_bot_api(method, payload=None, timeout=65):
    request = Request(
        f"{API_BASE}/{method}",
        data=json.dumps(payload or {}).encode("utf-8"),
        headers={"Content-Type": "application/json"},
        method="POST"
    )

    try:
        with urlopen(request, timeout=timeout) as response:
            result = json.loads(response.read().decode("utf-8"))
    except HTTPError as error:
        body = error.read().decode("utf-8", errors="replace")
        raise RuntimeError(
            f"Telegram Bot API returned HTTP {error.code}: {body}"
        ) from error
    except URLError as error:
        raise RuntimeError(
            f"Telegram Bot API connection failed: {error}"
        ) from error

    if not result.get("ok"):
        raise RuntimeError(
            f"Telegram Bot API error {result.get('error_code')}: "
            f"{result.get('description', 'unknown error')}"
        )

    return result["result"]


def _load_next_offset():
    try:
        with open(OFFSET_PATH, "r", encoding="utf-8") as offset_file:
            return json.load(offset_file).get("next_offset")
    except FileNotFoundError:
        return None
    except Exception:
        logger.exception(
            "Could not read the Bot API update offset; starting without one"
        )
        return None


def _save_next_offset(next_offset):
    os.makedirs(os.path.dirname(OFFSET_PATH), exist_ok=True)
    temporary_path = f"{OFFSET_PATH}.tmp"

    with open(temporary_path, "w", encoding="utf-8") as offset_file:
        json.dump({"next_offset": next_offset}, offset_file)

    os.replace(temporary_path, OFFSET_PATH)


def _copy_welcome_messages(user_chat_id):
    try:
        with open(WELCOME_PATH, "r", encoding="utf-8") as welcome_file:
            messages = json.load(welcome_file)
    except Exception:
        logger.exception("Could not load %s", WELCOME_PATH)
        return False

    if not messages:
        logger.warning("No welcome messages are configured")
        return False

    sent_count = 0

    for message in messages:
        try:
            _call_bot_api(
                "copyMessage",
                {
                    "chat_id": user_chat_id,
                    "from_chat_id": message["chat_id"],
                    "message_id": message["message_id"]
                },
                timeout=15
            )
            sent_count += 1
        except Exception:
            logger.exception(
                "Welcome copy failed for request chat %s after %s of %s messages",
                user_chat_id,
                sent_count,
                len(messages)
            )
            return False

    logger.info("Welcome delivered: %s message(s)", sent_count)
    return True


def _handle_join_request(update):
    join_request = update.get("chat_join_request")
    if not join_request:
        return

    request_chat_id = join_request.get("chat", {}).get("id")
    if request_chat_id != TARGET_CHANNEL_ID:
        logger.info("Ignoring a join request for a different chat")
        return

    user_chat_id = join_request.get("user_chat_id")
    if user_chat_id is None:
        logger.error("Join request did not include user_chat_id; welcome was not sent")
        return

    # Keep the request pending while using this temporary chat ID.
    # A human admin decides later whether to approve or decline it.
    _copy_welcome_messages(user_chat_id)


def run_join_request_polling():
    try:
        webhook_info = _call_bot_api("getWebhookInfo", timeout=15)
    except Exception:
        logger.exception("Could not check the bot webhook; join polling will not start")
        return

    if webhook_info.get("url"):
        logger.error(
            "A Telegram webhook is configured. Long polling was not started; "
            "remove or migrate that webhook before using this poller."
        )
        return

    next_offset = _load_next_offset()
    logger.info(
        "Bot API join-request polling started for channel %s",
        TARGET_CHANNEL_ID
    )

    while True:
        payload = {
            "timeout": LONG_POLL_SECONDS,
            "allowed_updates": ["chat_join_request"]
        }
        if next_offset is not None:
            payload["offset"] = next_offset

        try:
            updates = _call_bot_api(
                "getUpdates",
                payload,
                timeout=LONG_POLL_SECONDS + 15
            )

            for update in updates:
                try:
                    _handle_join_request(update)
                except Exception:
                    logger.exception(
                        "Unexpected error processing join-request update %s",
                        update.get("update_id")
                    )

                next_offset = update["update_id"] + 1
                _save_next_offset(next_offset)

        except Exception:
            logger.exception("Bot API polling failed; retrying in 5 seconds")
            time.sleep(5)
