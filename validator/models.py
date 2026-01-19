from django.db import models


class ImageAnalysis(models.Model):
    filename = models.CharField(max_length=255)
    width = models.IntegerField()
    height = models.IntegerField()
    resolution = models.BigIntegerField(help_text="Total pixels = width x height")
    blur_score = models.FloatField(help_text="Variance of grayscale values")
    is_blurry = models.BooleanField(default=False)
    image_hash = models.CharField(max_length=64, db_index=True)
    is_duplicate = models.BooleanField(default=False)
    duplicate_of = models.CharField(max_length=255, blank=True, default="")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at", "filename"]

    def __str__(self):
        return f"{self.filename} ({self.width}x{self.height})"
