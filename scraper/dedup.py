"""
E'lon matnini takrorlikni aniqlash uchun normalizatsiya va hash.
Backend cargo/dedup.py bilan bir xil mantiq — bir xil matn bir xil hash beradi.
"""
import re
import time
import hashlib
from collections import OrderedDict


def normalize_text(text: str) -> str:
    if not text:
        return ""
    text = text.lower()
    text = re.sub(r"https?://\S+", "", text)
    text = re.sub(r"\s+", " ", text)
    return text.strip()


def content_hash(text: str) -> str:
    return hashlib.sha256(normalize_text(text).encode("utf-8")).hexdigest()


class RecentHashCache:
    """
    Oxirgi ko'rilgan e'lon hashlarini xotirada saqlaydi (LRU).
    AI'ga yuborishdan OLDIN takrorni ushlab, OpenAI chaqiruvini tejaydi.
    """
    def __init__(self, maxsize: int = 5000):
        self.maxsize = maxsize
        self._data: OrderedDict[str, None] = OrderedDict()

    def seen(self, h: str) -> bool:
        """Hash yaqinda ko'rilgan bo'lsa True. Aks holda qo'shadi va False qaytaradi."""
        if h in self._data:
            self._data.move_to_end(h)
            return True
        self._data[h] = None
        if len(self._data) > self.maxsize:
            self._data.popitem(last=False)
        return False


class PhoneWindowCache:
    """
    Telefon raqami + qo'pol yo'nalish kaliti bo'yicha, oxirgi `window_seconds`
    ichida ko'rilgan qayta postlarni ushlaydi — matn o'zgartirilgan (narx,
    "hali bor" kabi so'z qo'shilgan) bo'lsa ham. RecentHashCache faqat
    so'zma-so'z bir xil matnni ushlaydi, bu esa reworded qayta postlarni
    ham AI'ga yubormasdan tejaydi.

    Tavakkal: bitta dispetcher bir necha soat ichida bir xil yo'nalishga
    HAQIQIY ikkinchi yukni e'lon qilsa, u ham qayta post deb hisoblanib
    o'tkazib yuborilishi mumkin — narx/tezlik uchun ongli kelishuv.
    """
    def __init__(self, window_seconds: int = 3 * 3600, max_size: int = 20000):
        self.window_seconds = window_seconds
        self.max_size = max_size
        self._data: dict[str, float] = {}

    def seen(self, key: str) -> bool:
        if not key:
            return False
        now = time.time()
        self._prune(now)
        last = self._data.get(key)
        self._data[key] = now
        return last is not None and (now - last) < self.window_seconds

    def _prune(self, now: float) -> None:
        if len(self._data) <= self.max_size:
            return
        cutoff = now - self.window_seconds
        expired = [k for k, t in self._data.items() if t < cutoff]
        for k in expired:
            del self._data[k]
