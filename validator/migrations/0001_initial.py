from django.db import migrations, models


class Migration(migrations.Migration):
    initial = True

    dependencies = []

    operations = [
        migrations.CreateModel(
            name="ImageAnalysis",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("filename", models.CharField(max_length=255)),
                ("width", models.IntegerField()),
                ("height", models.IntegerField()),
                ("resolution", models.BigIntegerField(help_text="Total pixels = width x height")),
                ("blur_score", models.FloatField(help_text="Variance of grayscale values")),
                ("is_blurry", models.BooleanField(default=False)),
                ("image_hash", models.CharField(db_index=True, max_length=64)),
                ("is_duplicate", models.BooleanField(default=False)),
                ("duplicate_of", models.CharField(blank=True, default="", max_length=255)),
                ("created_at", models.DateTimeField(auto_now_add=True)),
            ],
            options={
                "ordering": ["-created_at", "filename"],
            },
        ),
    ]

