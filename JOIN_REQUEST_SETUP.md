# Join-request welcome setup

The bot sends the configured welcome messages as soon as a request arrives, then leaves the request pending for a human admin to review in Telegram.

## Required settings

Add `TARGET_CHANNEL_ID` to the bot's environment. Use the target channel's numeric Telegram chat ID (usually a negative ID beginning with `-100`). Keep the existing `API_ID`, `API_HASH`, `BOT_TOKEN`, `ADMIN_ID`, and `STORAGE_CHANNEL_ID` values as well.

## Telegram permissions

- Make the bot an administrator in the target channel with the `can_invite_users` right.
- Make sure the bot can read the source messages in the storage channel used by `data/welcome.json`.
- Keep manual approval enabled for the channel. This code does not approve or decline join requests.

## Polling

The join-request handler uses Bot API long polling for `chat_join_request` updates. Do not run multiple copies of the poller for the same bot token. It checks `getWebhookInfo` and stops if a webhook is configured; it will not remove a webhook automatically.

Telegram only allows the temporary `user_chat_id` to be used for messages for five minutes, until the request is processed, and if another admin has not contacted the user. The handler uses this ID immediately and leaves approval to the admin.

The current `data/welcome.json` contains two message references. Use the existing `/setwelcome` and `/done` flow to replace or add messages.
