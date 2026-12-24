from django.db import models


class UserProfile(models.Model):
    SUBSCRIPTION_CHOICES = [("free", "Free"), ("pro", "Pro")]

    telegram_user_id = models.BigIntegerField(unique=True, db_index=True)
    telegram_username = models.CharField(max_length=255, null=True, blank=True)
    first_name = models.CharField(max_length=255, blank=True)
    last_name = models.CharField(max_length=255, blank=True)
    phone_number = models.CharField(max_length=20, null=True, blank=True)
    is_registered = models.BooleanField(default=False)
    registration_step = models.CharField(max_length=50, null=True, blank=True)
    subscription_tier = models.CharField(
        max_length=10, choices=SUBSCRIPTION_CHOICES, default="free"
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = "Foydalanuvchi"
        verbose_name_plural = "Foydalanuvchilar"

    def __str__(self):
        return f"{self.first_name} {self.last_name} (@{self.telegram_username})"

    # DRF autentifikatsiya request.user.is_authenticated ni tekshiradi
    @property
    def is_authenticated(self):
        return True

    @property
    def is_anonymous(self):
        return False
