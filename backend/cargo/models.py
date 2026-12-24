from django.db import models
from django.conf import settings


class SourceGroup(models.Model):
    telegram_chat_id = models.BigIntegerField(unique=True, db_index=True)
    title = models.CharField(max_length=255)
    username = models.CharField(max_length=255, null=True, blank=True)
    is_active = models.BooleanField(default=True)
    last_scraped_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = "Manba guruh"
        verbose_name_plural = "Manba guruhlar"

    def __str__(self):
        return f"{self.title} ({self.telegram_chat_id})"


class CargoListing(models.Model):
    source_group = models.ForeignKey(
        SourceGroup, on_delete=models.SET_NULL, null=True, blank=True, related_name="listings"
    )
    telegram_message_id = models.BigIntegerField(db_index=True)
    raw_text = models.TextField()
    content_hash = models.CharField(max_length=64, db_index=True, blank=True, default="")
    listing_key = models.CharField(max_length=64, db_index=True, blank=True, default="")
    origin_region = models.CharField(max_length=100, db_index=True, blank=True)
    destination_region = models.CharField(max_length=100, db_index=True, null=True, blank=True)
    cargo_type = models.CharField(max_length=100, db_index=True, blank=True)
    cargo_weight_kg = models.IntegerField(null=True, blank=True)
    cargo_volume_m3 = models.FloatField(null=True, blank=True)
    vehicle_type = models.CharField(max_length=100, null=True, blank=True, db_index=True)
    price = models.CharField(max_length=255, null=True, blank=True)
    contact_info = models.CharField(max_length=255, null=True, blank=True)
    posted_at = models.DateTimeField(db_index=True)
    is_active = models.BooleanField(default=True, db_index=True)
    ai_parsed = models.BooleanField(default=False)
    ai_confidence = models.FloatField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = "Yuk e'loni"
        verbose_name_plural = "Yuk e'lonlari"
        indexes = [
            models.Index(fields=["origin_region", "is_active"]),
            models.Index(fields=["destination_region", "is_active"]),
            models.Index(fields=["cargo_type", "is_active"]),
            models.Index(fields=["posted_at", "is_active"]),
        ]
        ordering = ["-posted_at"]

    def __str__(self):
        return f"{self.origin_region} → {self.destination_region} | {self.cargo_type}"
