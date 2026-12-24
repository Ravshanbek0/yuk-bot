from django.contrib import admin
from .models import SearchQuery


@admin.register(SearchQuery)
class SearchQueryAdmin(admin.ModelAdmin):
    list_display = ["user", "query_text", "results_count", "source", "created_at"]
    list_filter = ["source", "created_at"]
    readonly_fields = ["parsed_filters", "created_at"]
