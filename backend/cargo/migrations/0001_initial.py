from django.conf import settings
from django.db import migrations, models
import django.db.models.deletion

USE_POSTGRES = getattr(settings, "USE_POSTGRES", False)

# PostgreSQL'da pg_trgm extension va GIN trigram indeks; SQLite'da o'tkazib yuboriladi
if USE_POSTGRES:
    import django.contrib.postgres.indexes
    pg_operations_pre = [
        migrations.RunSQL("CREATE EXTENSION IF NOT EXISTS pg_trgm;", reverse_sql=""),
    ]
    pg_operations_post = [
        migrations.AddIndex(
            model_name="cargolisting",
            index=django.contrib.postgres.indexes.GinIndex(
                fields=["raw_text"],
                name="cargo_raw_text_gin",
                opclasses=["gin_trgm_ops"],
            ),
        ),
    ]
else:
    pg_operations_pre = []
    pg_operations_post = []


class Migration(migrations.Migration):
    initial = True
    dependencies = []

    operations = pg_operations_pre + [
        migrations.CreateModel(
            name="SourceGroup",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("telegram_chat_id", models.BigIntegerField(db_index=True, unique=True)),
                ("title", models.CharField(max_length=255)),
                ("username", models.CharField(blank=True, max_length=255, null=True)),
                ("is_active", models.BooleanField(default=True)),
                ("last_scraped_at", models.DateTimeField(blank=True, null=True)),
                ("created_at", models.DateTimeField(auto_now_add=True)),
            ],
            options={"verbose_name": "Manba guruh", "verbose_name_plural": "Manba guruhlar"},
        ),
        migrations.CreateModel(
            name="CargoListing",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("source_group", models.ForeignKey(
                    blank=True, null=True,
                    on_delete=django.db.models.deletion.SET_NULL,
                    related_name="listings", to="cargo.sourcegroup"
                )),
                ("telegram_message_id", models.BigIntegerField(db_index=True)),
                ("raw_text", models.TextField()),
                ("origin_region", models.CharField(blank=True, db_index=True, max_length=100)),
                ("destination_region", models.CharField(blank=True, db_index=True, max_length=100, null=True)),
                ("cargo_type", models.CharField(blank=True, db_index=True, max_length=100)),
                ("cargo_weight_kg", models.IntegerField(blank=True, null=True)),
                ("cargo_volume_m3", models.FloatField(blank=True, null=True)),
                ("vehicle_type", models.CharField(blank=True, db_index=True, max_length=100, null=True)),
                ("price", models.CharField(blank=True, max_length=255, null=True)),
                ("contact_info", models.CharField(blank=True, max_length=255, null=True)),
                ("posted_at", models.DateTimeField(db_index=True)),
                ("is_active", models.BooleanField(db_index=True, default=True)),
                ("ai_parsed", models.BooleanField(default=False)),
                ("ai_confidence", models.FloatField(blank=True, null=True)),
                ("created_at", models.DateTimeField(auto_now_add=True)),
            ],
            options={
                "verbose_name": "Yuk e'loni",
                "verbose_name_plural": "Yuk e'lonlari",
                "ordering": ["-posted_at"],
            },
        ),
        migrations.AddIndex(
            model_name="cargolisting",
            index=models.Index(fields=["origin_region", "is_active"], name="cargo_origin_active_idx"),
        ),
        migrations.AddIndex(
            model_name="cargolisting",
            index=models.Index(fields=["destination_region", "is_active"], name="cargo_dest_active_idx"),
        ),
        migrations.AddIndex(
            model_name="cargolisting",
            index=models.Index(fields=["cargo_type", "is_active"], name="cargo_type_active_idx"),
        ),
        migrations.AddIndex(
            model_name="cargolisting",
            index=models.Index(fields=["posted_at", "is_active"], name="cargo_posted_active_idx"),
        ),
    ] + pg_operations_post
