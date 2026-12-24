"""
Telegram guruhini manba sifatida qo'shadigan command.

Ishlatish: python manage.py add_source_group -1001234567890 "Yuk Toshkent"
"""
from django.core.management.base import BaseCommand
from cargo.models import SourceGroup


class Command(BaseCommand):
    help = "Yangi manba guruh qo'shadi"

    def add_arguments(self, parser):
        parser.add_argument("chat_id", type=int, help="Telegram chat_id (manfiy bo'lishi mumkin)")
        parser.add_argument("title", type=str, help="Guruh nomi")
        parser.add_argument("--username", type=str, default=None, help="@username (ixtiyoriy)")

    def handle(self, *args, **options):
        group, created = SourceGroup.objects.get_or_create(
            telegram_chat_id=options["chat_id"],
            defaults={
                "title": options["title"],
                "username": options.get("username"),
            },
        )
        if created:
            self.stdout.write(self.style.SUCCESS(f"Guruh qo'shildi: {group}"))
        else:
            self.stdout.write(self.style.WARNING(f"Guruh allaqachon mavjud: {group}"))
