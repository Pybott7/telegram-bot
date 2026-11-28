import logging
import threading

from pyrogram import Client

from config import (
    API_ID,
    API_HASH,
    BOT_TOKEN
)

from handlers.bot_api_join import run_join_request_polling
from handlers.start import load_start_handler
from handlers.users import load_users_handler
from handlers.broadcast import load_broadcast_handler
from handlers.setwelcome import load_setwelcome_handler

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(name)s: %(message)s"
)

# ==========================================
# CREATE BOT CLIENT
# ==========================================

app = Client(
    "bot",
    api_id=API_ID,
    api_hash=API_HASH,
    bot_token=BOT_TOKEN
)

# ==========================================
# LOAD HANDLERS
# ==========================================

load_start_handler(app)
load_users_handler(app)
load_broadcast_handler(app)
load_setwelcome_handler(app)

# ==========================================
# START BOT
# ==========================================

print("BOT RUNNING ✅")

join_request_thread = threading.Thread(
    target=run_join_request_polling,
    name="join-request-bot-api",
    daemon=True
)
join_request_thread.start()

app.run()
