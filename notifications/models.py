"""
Notifications app — Email notification tracking.
"""

from django.db import models
from core.models import TimeStampedModel


class EmailNotification(TimeStampedModel):
    """Tracks emails sent to customers for audit and debugging."""

    class Status(models.TextChoices):
        PENDING = 'pending', 'Pending'
        SENT = 'sent', 'Sent'
        FAILED = 'failed', 'Failed'

    class NotificationType(models.TextChoices):
        TICKET_CREATED = 'ticket_created', 'Ticket Created'
        STATUS_CHANGED = 'status_changed', 'Status Changed'
        INVOICE_SENT = 'invoice_sent', 'Invoice Sent'

    ticket = models.ForeignKey(
        'tickets.RepairTicket', on_delete=models.CASCADE,
        related_name='email_notifications'
    )
    notification_type = models.CharField(
        max_length=30, choices=NotificationType.choices
    )
    recipient_email = models.EmailField()
    subject = models.CharField(max_length=300)
    body = models.TextField(blank=True, default='')
    status = models.CharField(
        max_length=20, choices=Status.choices,
        default=Status.PENDING
    )
    sent_at = models.DateTimeField(null=True, blank=True)
    error_message = models.TextField(blank=True, default='')

    class Meta:
        ordering = ['-created_at']
        verbose_name = 'Email Notification'
        verbose_name_plural = 'Email Notifications'

    def __str__(self):
        return f'{self.get_notification_type_display()} → {self.recipient_email} ({self.get_status_display()})'
