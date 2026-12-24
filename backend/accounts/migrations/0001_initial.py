from django.db import migrations, models


class Migration(migrations.Migration):
    initial = True
    dependencies = []

    operations = [
        migrations.CreateModel(
            name="UserProfile",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("telegram_user_id", models.BigIntegerField(db_index=True, unique=True)),
                ("telegram_username", models.CharField(blank=True, max_length=255, null=True)),
                ("first_name", models.CharField(blank=True, max_length=255)),
                ("last_name", models.CharField(blank=True, max_length=255)),
                ("phone_number", models.CharField(blank=True, max_length=20, null=True)),
                ("is_registered", models.BooleanField(default=False)),
                ("registration_step", models.CharField(blank=True, max_length=50, null=True)),
                ("subscription_tier", models.CharField(
                    choices=[("free", "Free"), ("pro", "Pro")],
                    default="free", max_length=10
                )),
                ("created_at", models.DateTimeField(auto_now_add=True)),
            ],
            options={"verbose_name": "Foydalanuvchi", "verbose_name_plural": "Foydalanuvchilar"},
        ),
    ]
