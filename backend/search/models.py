from django.db import models
from accounts.models import UserProfile


class SearchQuery(models.Model):
    SOURCE_CHOICES = [("bot", "Telegram Bot"), ("web", "Web App")]

    user = models.ForeignKey(
        UserProfile, on_delete=models.SET_NULL, null=True, blank=True, related_name="search_queries"
    )
    query_text = models.TextField(null=True, blank=True)
    parsed_filters = models.JSONField(default=dict)
    results_count = models.IntegerField(default=0)
    source = models.CharField(max_length=10, choices=SOURCE_CHOICES, default="web")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = "Qidiruv tarixi"
        verbose_name_plural = "Qidiruv tarixi"
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.user} | {self.query_text[:50] if self.query_text else 'filter'} | {self.created_at}"
