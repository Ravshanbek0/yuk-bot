from django.db import migrations, models
import django.db.models.deletion


class Migration(migrations.Migration):
    initial = True
    dependencies = [
        ("accounts", "0001_initial"),
    ]

    operations = [
        migrations.CreateModel(
            name="SearchQuery",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("user", models.ForeignKey(
                    blank=True, null=True,
                    on_delete=django.db.models.deletion.SET_NULL,
                    related_name="search_queries", to="accounts.userprofile"
                )),
                ("query_text", models.TextField(blank=True, null=True)),
                ("parsed_filters", models.JSONField(default=dict)),
                ("results_count", models.IntegerField(default=0)),
                ("source", models.CharField(
                    choices=[("bot", "Telegram Bot"), ("web", "Web App")],
                    default="web", max_length=10
                )),
                ("created_at", models.DateTimeField(auto_now_add=True)),
            ],
            options={
                "verbose_name": "Qidiruv tarixi",
                "verbose_name_plural": "Qidiruv tarixi",
                "ordering": ["-created_at"],
            },
        ),
    ]
