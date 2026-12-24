from django.test import TestCase
from unittest.mock import patch
import time
import hashlib
import hmac
import json


class TelegramAuthTests(TestCase):
    def _make_init_data(self, user_dict: dict, bot_token: str = "test_token") -> str:
        """Test uchun to'g'ri HMAC bilan initData yaratadi."""
        user_json = json.dumps(user_dict, separators=(",", ":"))
        auth_date = int(time.time())
        params = {"auth_date": str(auth_date), "user": user_json}
        check_string = "\n".join(f"{k}={v}" for k, v in sorted(params.items()))
        secret = hmac.new(b"WebAppData", bot_token.encode(), hashlib.sha256).digest()
        hash_val = hmac.new(secret, check_string.encode(), hashlib.sha256).hexdigest()
        return f"auth_date={auth_date}&user={user_json}&hash={hash_val}"

    @patch("accounts.telegram_auth.settings")
    def test_valid_init_data(self, mock_settings):
        mock_settings.BOT_TOKEN = "test_token"
        from accounts.telegram_auth import verify_telegram_init_data
        user = {"id": 123456, "first_name": "Test", "username": "testuser"}
        init_data = self._make_init_data(user, "test_token")
        result = verify_telegram_init_data(init_data)
        self.assertIsNotNone(result)
        self.assertEqual(result["id"], 123456)

    @patch("accounts.telegram_auth.settings")
    def test_invalid_hash(self, mock_settings):
        mock_settings.BOT_TOKEN = "test_token"
        from accounts.telegram_auth import verify_telegram_init_data
        result = verify_telegram_init_data("auth_date=1000&user={}&hash=invalidddd")
        self.assertIsNone(result)
