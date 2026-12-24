"""
Mavjud e'lonlarda vehicle_type ni standart nomga keltiradi.
"Фура", "Fura tent", "tent fura" -> "Tent"/"Fura" kabi.

Ishlatish: python manage.py normalize_existing
"""
from django.core.management.base import BaseCommand
from cargo.models import CargoListing
from cargo.constants import normalize_vehicle


class Command(BaseCommand):
    help = "Mavjud e'lonlarda vehicle_type ni standartlashtiradi"

    def handle(self, *args, **options):
        qs = CargoListing.objects.exclude(vehicle_type__isnull=True).exclude(vehicle_type="")
        total = qs.count()
        self.stdout.write(f"Tekshirilmoqda: {total} ta e'lon...")

        changed = 0
        batch = []
        for listing in qs.iterator(chunk_size=500):
            new_val = normalize_vehicle(listing.vehicle_type)
            if new_val != listing.vehicle_type:
                listing.vehicle_type = new_val
                batch.append(listing)
                changed += 1
            if len(batch) >= 500:
                CargoListing.objects.bulk_update(batch, ["vehicle_type"])
                batch = []
        if batch:
            CargoListing.objects.bulk_update(batch, ["vehicle_type"])

        # Natijani ko'rsatish
        distinct = (
            CargoListing.objects.exclude(vehicle_type="")
            .exclude(vehicle_type__isnull=True)
            .values_list("vehicle_type", flat=True)
            .distinct()
        )
        clean = sorted(set(x for x in distinct if x))
        self.stdout.write(self.style.SUCCESS(f"O'zgartirildi: {changed} ta"))
        self.stdout.write(f"Hozirgi mashina turlari ({len(clean)} xil): {clean}")
