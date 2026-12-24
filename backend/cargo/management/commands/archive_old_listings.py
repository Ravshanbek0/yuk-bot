"""
Eski yuk e'lonlarini arxivlovchi management command.
Cron yoki Docker healthcheck orqali ishga tushiriladi.

Ishlatish: python manage.py archive_old_listings --hours 48
"""
from django.core.management.base import BaseCommand
from django.utils import timezone
from datetime import timedelta
from cargo.models import CargoListing


class Command(BaseCommand):
    help = "48 soatdan eski e'lonlarni is_active=False qiladi"

    def add_arguments(self, parser):
        parser.add_argument("--hours", type=int, default=48, help="Necha soatdan eski (standart: 48)")

    def handle(self, *args, **options):
        hours = options["hours"]
        cutoff = timezone.now() - timedelta(hours=hours)
        updated = CargoListing.objects.filter(
            is_active=True, posted_at__lt=cutoff
        ).update(is_active=False)
        self.stdout.write(self.style.SUCCESS(f"{updated} ta e'lon arxivlandi (>{hours} soat)"))
