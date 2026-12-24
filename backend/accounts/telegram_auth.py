import hashlib
import hmac
import json
import time
from urllib.parse import unquote
from django.conf import settings


def verify_telegram_init_data(init_data: str) -> dict | None:
    """
    Telegram WebApp initData yoki Login Widget ma'lumotlarini HMAC-SHA256 orqali tekshiradi.
    Muvaffaqiyatli bo'lsa foydalanuvchi ma'lumotlarini dict ko'rinishida qaytaradi, aks holda None.
    """
    try:
        params = {}
        for pair in init_data.split("&"):
            key, _, value = pair.partition("=")
            params[unquote(key)] = unquote(value)

        received_hash = params.pop("hash", None)
        if not received_hash:
            return None

        # 48 soatdan eski tokenlarni rad etish
        auth_date = int(params.get("auth_date", 0))
        if time.time() - auth_date > 86400 * 2:
            return None

        data_check_string = "\n".join(
            f"{k}={v}" for k, v in sorted(params.items())
        )

        secret_key = hmac.new(
            b"WebAppData", settings.BOT_TOKEN.encode(), hashlib.sha256
        ).digest()

        expected_hash = hmac.new(
            secret_key, data_check_string.encode(), hashlib.sha256
        ).hexdigest()

        if not hmac.compare_digest(expected_hash, received_hash):
            return None

        user_data = json.loads(params.get("user", "{}"))
        return user_data

    except Exception:
        return None


def verify_telegram_login_widget(data: dict) -> dict | None:
    """
    Telegram Login Widget (veb sayt) uchun alohida verifikatsiya.
    """
    try:
        received_hash = data.pop("hash", None)
        if not received_hash:
            return None

        auth_date = int(data.get("auth_date", 0))
        if time.time() - auth_date > 86400:
            return None

        check_string = "\n".join(f"{k}={v}" for k, v in sorted(data.items()))

        secret_key = hashlib.sha256(settings.BOT_TOKEN.encode()).digest()
        expected_hash = hmac.new(
            secret_key, check_string.encode(), hashlib.sha256
        ).hexdigest()

        if not hmac.compare_digest(expected_hash, received_hash):
            return None

        return data

    except Exception:
        return None
