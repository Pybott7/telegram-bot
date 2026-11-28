# Join-request welcome setup

The bot sends the configured welcome posts as soon as a join request arrives, then leaves the request pending for a human admin to review in Telegram.

## Required settings

Set these values in the bot's environment:

- `API_ID`
- `API_HASH`
- `BOT_TOKEN`
- `ADMIN_ID`
- `TARGET_CHANNEL_ID` — the target channel's numeric Telegram chat ID, usually a negative ID beginning with `-100`

## Telegram permissions

- Make the bot an administrator in the target channel with the `can_invite_users` right.
- Add the bot to the source channel and make sure it can access the posts you want to use.
- Keep manual approval enabled for the target channel. This code does not approve or decline join requests.

## Set welcome posts

1. Send `/setwelcome` to the bot.
2. Send one or more message links from the source channel. You can send several links in one message or send them one by one.
3. Send `/done` to save the list.

For a private channel, links such as `https://t.me/c/3943746088/51` are supported. Public channel links such as `https://t.me/channelname/51` are supported too. The bot saves the channel and message IDs, then copies the original posts to each requester; it does not send the links.

Starting `/setwelcome` again replaces the current welcome list. The current `data/welcome.json` already contains message references until a new list is saved.

## Polling

The join-request handler uses Bot API long polling for `chat_join_request` updates. Do not run multiple copies of the poller for the same bot token. It checks `getWebhookInfo` and stops if a webhook is configured; it will not remove a webhook automatically.

Telegram only allows the temporary `user_chat_id` to be used for messages for five minutes, until the request is processed, and if another admin has not contacted the user. The handler uses this ID immediately and leaves approval to the admin.
