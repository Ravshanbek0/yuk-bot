"""Point Telegram at this server (or look at, or remove, that setting).

The bot's token is read from the environment only, never from an argument, so it does not end
up in a shell history, and it is never printed. The server itself does not need it: this
command is run from your own machine, once.

    TELEGRAM_BOT_TOKEN=... TELEGRAM_WEBHOOK_SECRET=... TELEGRAM_WEBAPP_URL=... \\
        python manage.py telegram_webhook set --api https://your-api.onrender.com
    python manage.py telegram_webhook info
    python manage.py telegram_webhook delete

`set` registers the webhook with the secret the server checks, and, when TELEGRAM_WEBAPP_URL is
set, makes the chat's menu button open the site as a Web App.
"""

import json
import os
import urllib.error
import urllib.request
from argparse import ArgumentParser
from typing import Any

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError

TELEGRAM_API = "https://api.telegram.org"
WEBHOOK_PATH = "/api/v1/telegram/webhook"
MENU_BUTTON_TEXT = "Xarita"
# A small free server: a few updates at a time is plenty.
MAX_CONNECTIONS = 5


def call(token: str, method: str, payload: dict[str, Any] | None = None) -> Any:
    """One Bot API call. Errors say what Telegram said, never the address (it holds the token)."""
    # The address is a fixed https URL, so no `file:` or custom scheme can get in.
    request = urllib.request.Request(  # noqa: S310
        f"{TELEGRAM_API}/bot{token}/{method}",
        data=json.dumps(payload or {}).encode(),
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    try:
        with urllib.request.urlopen(request, timeout=20) as response:  # noqa: S310
            body = json.load(response)
    except urllib.error.HTTPError as error:
        try:
            body = json.load(error)
        except ValueError:
            body = {}
        body.setdefault("ok", False)
        body.setdefault("description", f"HTTP {error.code}")
    except (urllib.error.URLError, TimeoutError) as error:
        raise CommandError("Could not reach Telegram. Check the connection.") from error
    if not body.get("ok"):
        raise CommandError(f"Telegram refused {method}: {body.get('description', 'no reason')}")
    return body.get("result")


class Command(BaseCommand):
    help = "Set, show or remove the Telegram webhook of the demo bot."

    def add_arguments(self, parser: ArgumentParser) -> None:
        actions = parser.add_subparsers(dest="action", required=True)
        set_parser = actions.add_parser("set", help="register this API with Telegram")
        set_parser.add_argument(
            "--api", required=True, help="the API's public address, e.g. https://x.onrender.com"
        )
        actions.add_parser("info", help="what Telegram has, and its last delivery error")
        actions.add_parser("delete", help="stop Telegram sending messages to the API")

    def handle(self, *args: Any, **options: Any) -> None:
        token = os.environ.get("TELEGRAM_BOT_TOKEN", "").strip()
        if not token:
            raise CommandError("Set TELEGRAM_BOT_TOKEN in the environment (from BotFather).")
        action = options["action"]
        if action == "set":
            self._set(token, options["api"])
        elif action == "info":
            self._info(token)
        else:
            call(token, "deleteWebhook")
            self.stdout.write("Webhook removed.")

    def _set(self, token: str, api: str) -> None:
        if not api.startswith("https://"):
            raise CommandError("--api must be an https:// address: Telegram only calls https.")
        if not settings.TELEGRAM_WEBHOOK_SECRET:
            raise CommandError("Set TELEGRAM_WEBHOOK_SECRET (the same value as on the server).")
        url = api.rstrip("/") + WEBHOOK_PATH
        call(
            token,
            "setWebhook",
            {
                "url": url,
                "secret_token": settings.TELEGRAM_WEBHOOK_SECRET,
                "allowed_updates": ["message"],
                "max_connections": MAX_CONNECTIONS,
                "drop_pending_updates": True,
            },
        )
        self.stdout.write(f"Webhook set: {url}")
        if settings.TELEGRAM_WEBAPP_URL:
            call(
                token,
                "setChatMenuButton",
                {
                    "menu_button": {
                        "type": "web_app",
                        "text": MENU_BUTTON_TEXT,
                        "web_app": {"url": settings.TELEGRAM_WEBAPP_URL},
                    }
                },
            )
            self.stdout.write(f"Menu button opens: {settings.TELEGRAM_WEBAPP_URL}")
        else:
            self.stdout.write("TELEGRAM_WEBAPP_URL is empty: no menu button was set.")

    def _info(self, token: str) -> None:
        info = call(token, "getWebhookInfo") or {}
        self.stdout.write(f"url: {info.get('url') or '(none)'}")
        self.stdout.write(f"pending updates: {info.get('pending_update_count', 0)}")
        if info.get("last_error_message"):
            self.stdout.write(f"last error: {info['last_error_message']}")
