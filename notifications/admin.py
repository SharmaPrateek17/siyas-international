from django.contrib import admin
from .models import EmailNotification


@admin.register(EmailNotification)
class EmailNotificationAdmin(admin.ModelAdmin):
    list_display = ('notification_type', 'recipient_email', 'subject', 'status', 'sent_at')
    list_filter = ('notification_type', 'status', 'created_at')
    search_fields = ('recipient_email', 'subject')
    readonly_fields = ('created_at',)
