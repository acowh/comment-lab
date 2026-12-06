from django.db import models


class Analysis(models.Model):
    query = models.CharField(max_length=100)
    company = models.CharField(max_length=200)
    stock_code = models.CharField(max_length=30)
    original = models.JSONField(default=list)
    cleaned = models.JSONField(default=list)
    augmented = models.JSONField(default=list)
    removed = models.JSONField(default=list)
    records = models.JSONField(default=list)
    iqr = models.JSONField(default=dict)
    summary = models.TextField(blank=True)
    warning = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']
