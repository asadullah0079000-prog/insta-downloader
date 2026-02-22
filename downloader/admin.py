from django.contrib import admin
from .models import Download

@admin.register(Download)
class DownloadAdmin(admin.ModelAdmin):
    list_display = ['url', 'media_type', 'title', 'downloaded_at', 'ip_address']
    list_filter = ['media_type', 'downloaded_at']
    search_fields = ['url', 'title']
    readonly_fields = ['downloaded_at']