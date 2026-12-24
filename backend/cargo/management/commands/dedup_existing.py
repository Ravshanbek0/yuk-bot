"""
Mavjud bazadagi e'lonlarni tozalaydi:
1. content_hash bo'sh bo'lganlarni hisoblab to'ldiradi
2. Bir xil content_hash li takror e'lonlardan faqat eng yangisini qoldiradi,
   qolganlarini o'chiradi.

Ishlatish: python manage.py dedup_existing
"""
from django.core.management.base import BaseCommand
from cargo.models import CargoListing
from cargo.dedup import content_hash, listing_key


class Command(BaseCommand):
    help = "content_hash va listing_key to'ldiradi, takrorlarni o'chiradi"

    def handle(self, *args, **options):
        # 1) content_hash + listing_key backfill
        qs = CargoListing.objects.all()
        total = qs.count()
        self.stdout.write(f"Kalitlar to'ldirilmoqda: {total} ta e'lon...")
        batch = []
        for listing in qs.iterator(chunk_size=500):
            listing.content_hash = content_hash(listing.raw_text)
            listing.listing_key = listing_key(
                listing.contact_info or "", listing.origin_region or "", listing.destination_region or ""
            )
            batch.append(listing)
            if len(batch) >= 500:
                CargoListing.objects.bulk_update(batch, ["content_hash", "listing_key"])
                batch = []
        if batch:
            CargoListing.objects.bulk_update(batch, ["content_hash", "listing_key"])
        self.stdout.write(self.style.SUCCESS("Kalitlar to'ldirildi"))

        # 2) Takrorlarni o'chirish — content_hash YOKI listing_key bir xil bo'lsa
        self.stdout.write("Takrorlar qidirilmoqda (matn + telefon/yo'nalish)...")
        seen_content = set()
        seen_listing = set()
        to_delete = []
        # Eng yangisini (id katta) qoldiramiz
        for row in CargoListing.objects.values(
            "id", "content_hash", "listing_key"
        ).order_by("-id"):
            ch = row["content_hash"]
            lk = row["listing_key"]
            is_dup = (ch and ch in seen_content) or (lk and lk in seen_listing)
            if is_dup:
                to_delete.append(row["id"])
            else:
                if ch:
                    seen_content.add(ch)
                if lk:
                    seen_listing.add(lk)

        self.stdout.write(f"O'chiriladigan takrorlar: {len(to_delete)} ta")
        for i in range(0, len(to_delete), 1000):
            CargoListing.objects.filter(id__in=to_delete[i:i + 1000]).delete()

        remaining = CargoListing.objects.count()
        self.stdout.write(self.style.SUCCESS(
            f"Tozalandi. O'chirildi: {len(to_delete)} | Qolgan: {remaining}"
        ))
