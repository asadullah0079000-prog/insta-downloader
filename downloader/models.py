from django.db import models

class Download(models.Model):
    url = models.URLField()
    media_type = models.CharField(max_length=50, blank=True)
    title = models.CharField(max_length=255, blank=True)
    downloaded_at = models.DateTimeField(auto_now_add=True)
    ip_address = models.GenericIPAddressField(null=True, blank=True)

    def __str__(self):
        return f"{self.media_type} - {self.downloaded_at}"

    class Meta:
        ordering = ['-downloaded_at']