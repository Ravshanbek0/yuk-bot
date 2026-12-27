import hmac
import logging
from typing import Any

from django.conf import settings
from django.http import Http404
from drf_spectacular.utils import extend_schema
from rest_framework.exceptions import PermissionDenied, ValidationError
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.core.throttling import TelegramThrottle
from apps.tgbot.service import handle_update

logger = logging.getLogger(__name__)

# The header Telegram puts the webhook's secret in (set with `secret_token` in setWebhook).
WEBHOOK_HEADER = "X-Telegram-Bot-Api-Secret-Token"


class WebhookView(APIView):
    """Telegram posts every message to the bot here (set once with `telegram_webhook set`).

    The reply to the user is the response body: Telegram reads a JSON object with a `method`
    in it as a Bot API call. So the server needs no bot token and makes no request of its own,
    and a sleeping free server is woken by the very request that carries the message.

    Not part of the public API contract, so it stays out of the OpenAPI schema.
    """

    throttle_classes = [TelegramThrottle]

    @extend_schema(exclude=True)
    def post(self, request: Request) -> Response:
        secret = settings.TELEGRAM_WEBHOOK_SECRET
        if not secret:
            raise Http404  # the bot is switched off: the address does not exist
        given = request.headers.get(WEBHOOK_HEADER, "")
        if not hmac.compare_digest(given.encode(), secret.encode()):
            raise PermissionDenied("Wrong secret.")
        update: Any = request.data
        if not isinstance(update, dict):
            raise ValidationError({"body": ["Expected a JSON object."]})
        return Response(handle_update(update) or {})
