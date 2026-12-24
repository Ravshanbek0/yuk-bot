"""Backend bilan muloqot qiluvchi API client."""
import os
import time
import httpx
from typing import Optional

BACKEND_URL = os.environ.get("BACKEND_URL", "http://backend:8000")

# Token keshi: telegram_user_id -> (access_token, profile, expiry_ts)
_token_cache: dict[int, tuple] = {}
TOKEN_TTL = 6 * 3600  # 6 soat (backend tokeni 7 kun, lekin biz yangiroq saqlaymiz)


async def get_token(telegram_user: dict):
    """
    Foydalanuvchi uchun yangi token qaytaradi (keshdan yoki qayta auth orqali).
    Bot har amalda shu orqali ishlaydi — token eskirmaydi, 401 bo'lmaydi.
    """
    uid = telegram_user.get("id")
    cached = _token_cache.get(uid)
    if cached and cached[2] > time.time():
        return cached[0], cached[1]
    auth = await telegram_auth(telegram_user)
    if auth:
        _token_cache[uid] = (auth["access"], auth.get("profile", {}), time.time() + TOKEN_TTL)
        return auth["access"], auth.get("profile", {})
    return None, None


async def telegram_auth(telegram_user: dict) -> dict | None:
    """Telegram foydalanuvchisini autentifikatsiya qiladi va JWT oladi."""
    import hashlib
    import hmac
    import time
    import json

    bot_token = os.environ.get("BOT_TOKEN", "")
    user_json = json.dumps(telegram_user, ensure_ascii=False, separators=(",", ":"))
    auth_date = int(time.time())

    # Telegram standarti: data_check_string maydonlari "\n" bilan, sorted bo'lishi shart
    # (backend ham aynan shunday tekshiradi — aks holda hash mos kelmaydi -> 401)
    params = {"auth_date": str(auth_date), "user": user_json}
    data_check = "\n".join(f"{k}={v}" for k, v in sorted(params.items()))
    secret = hmac.new(b"WebAppData", bot_token.encode(), hashlib.sha256).digest()
    hash_val = hmac.new(secret, data_check.encode(), hashlib.sha256).hexdigest()

    # init_data esa URL formatda (& bilan) — backend uni & bo'yicha parse qiladi
    init_data = f"auth_date={auth_date}&user={user_json}&hash={hash_val}"

    async with httpx.AsyncClient() as client:
        try:
            resp = await client.post(
                f"{BACKEND_URL}/api/auth/telegram/",
                json={"init_data": init_data},
                timeout=10,
            )
            if resp.status_code == 200:
                return resp.json()
        except Exception:
            pass
    return None


async def update_profile(token: str, phone_number: str) -> bool:
    """Foydalanuvchi telefon raqamini yangilaydi."""
    async with httpx.AsyncClient() as client:
        try:
            resp = await client.patch(
                f"{BACKEND_URL}/api/auth/profile/me/",
                json={"phone_number": phone_number},
                headers={"Authorization": f"Bearer {token}"},
                timeout=10,
            )
            return resp.status_code == 200
        except Exception:
            return False


async def search_cargo(token: str, params: dict) -> dict:
    """Filter asosida yuk qidiradi."""
    async with httpx.AsyncClient() as client:
        try:
            resp = await client.get(
                f"{BACKEND_URL}/api/cargo/search/",
                params={k: v for k, v in params.items() if v},
                headers={"Authorization": f"Bearer {token}"},
                timeout=15,
            )
            if resp.status_code == 200:
                return resp.json()
        except Exception:
            pass
    return {"results": [], "count": 0}


async def ai_search_cargo(token: str, text: str) -> dict:
    """Erkin matn orqali yuk qidiradi."""
    async with httpx.AsyncClient() as client:
        try:
            resp = await client.post(
                f"{BACKEND_URL}/api/cargo/ai-search/",
                json={"text": text, "source": "bot"},
                headers={"Authorization": f"Bearer {token}"},
                timeout=20,
            )
            if resp.status_code == 200:
                return resp.json()
        except Exception:
            pass
    return {"results": [], "results_count": 0, "parsed_filters": {}}


async def _get_list(token: str, path: str, params: dict | None = None) -> list[str]:
    async with httpx.AsyncClient() as client:
        try:
            resp = await client.get(
                f"{BACKEND_URL}{path}",
                params={k: v for k, v in (params or {}).items() if v},
                headers={"Authorization": f"Bearer {token}"},
                timeout=10,
            )
            if resp.status_code == 200:
                return resp.json()
        except Exception:
            pass
    return []


async def get_origin_regions(token: str) -> list[str]:
    """Mavjud yuklardagi jo'natish regionlari."""
    return await _get_list(token, "/api/regions/", {"role": "origin"})


async def get_destination_regions(token: str, origin: str) -> list[str]:
    """Tanlangan origin'dan ketadigan mavjud manzillar."""
    return await _get_list(token, "/api/regions/", {"role": "destination", "origin": origin})


async def get_cargo_types(token: str, origin: str = "", destination: str = "") -> list[str]:
    return await _get_list(token, "/api/cargo-types/", {"origin": origin, "destination": destination})


async def get_vehicle_types(token: str, origin: str = "", destination: str = "", cargo_type: str = "") -> list[str]:
    return await _get_list(
        token, "/api/vehicle-types/",
        {"origin": origin, "destination": destination, "cargo_type": cargo_type},
    )
