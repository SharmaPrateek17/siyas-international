"""
Tickets app — Repair ticket lifecycle, assignments, and status tracking.
"""

import uuid
from django.db import models
from django.conf import settings
from django.utils import timezone
from core.models import TimeStampedModel


class RepairTicket(TimeStampedModel):
    """Core repair ticket — tracks a single repair job from intake to resolution."""

    class Status(models.TextChoices):
        ON_REVIEW = 'on_review', 'On Review'
        IN_PROGRESS = 'in_progress', 'In Progress'
        RESOLVED = 'resolved', 'Resolved'
        REJECTED = 'rejected', 'Rejected'

    class DeviceType(models.TextChoices):
        LAPTOP = 'laptop', 'Laptop'
        DESKTOP = 'desktop', 'Desktop'
        TABLET = 'tablet', 'Tablet'
        PHONE = 'phone', 'Phone'
        PRINTER = 'printer', 'Printer'
        OTHER = 'other', 'Other'

    # Ticket identification
    ticket_id = models.CharField(
        max_length=20, unique=True, db_index=True,
        help_text='Auto-generated: SI-YYYYMMDD-XXXX'
    )
    tracking_uuid = models.UUIDField(
        default=uuid.uuid4, unique=True, db_index=True,
        help_text='UUID for public tracking URL (not sequential)'
    )

    # Customer
    customer = models.ForeignKey(
        'customers.Customer', on_delete=models.CASCADE,
        related_name='tickets'
    )

    # Device information
    device_type = models.CharField(max_length=20, choices=DeviceType.choices)
    brand_model = models.CharField(
        max_length=200,
        help_text='Device brand and model (e.g., Dell Inspiron 15)'
    )
    problem_description = models.TextField(
        help_text='Customer description of the issue'
    )

    # Repair workflow
    status = models.CharField(
        max_length=20, choices=Status.choices,
        default=Status.ON_REVIEW, db_index=True
    )
    assigned_to = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL,
        null=True, blank=True, related_name='assigned_tickets',
        help_text='Technician assigned to this repair'
    )
    estimated_cost = models.DecimalField(
        max_digits=10, decimal_places=2, null=True, blank=True,
        help_text='Estimated repair cost in INR'
    )
    internal_notes = models.TextField(
        blank=True, default='',
        help_text='Staff-only notes (not visible to customer)'
    )

    # QR Code
    qr_code = models.ImageField(
        upload_to='qr_codes/', blank=True,
        help_text='QR code image linking to tracking page'
    )

    class Meta:
        ordering = ['-created_at']
        verbose_name = 'Repair Ticket'
        verbose_name_plural = 'Repair Tickets'

    def __str__(self):
        return f'{self.ticket_id} — {self.customer.full_name} ({self.get_status_display()})'

    @classmethod
    def generate_ticket_id(cls):
        """Generate unique ticket ID in format: SI-YYYYMMDD-XXXX"""
        today = timezone.now().strftime('%Y%m%d')
        prefix = f'SI-{today}-'
        last_ticket = cls.objects.filter(
            ticket_id__startswith=prefix
        ).order_by('-ticket_id').first()

        if last_ticket:
            last_number = int(last_ticket.ticket_id.split('-')[-1])
            new_number = last_number + 1
        else:
            new_number = 1

        return f'{prefix}{new_number:04d}'

    def save(self, *args, **kwargs):
        if not self.ticket_id:
            self.ticket_id = self.generate_ticket_id()
        super().save(*args, **kwargs)


class DeviceImage(TimeStampedModel):
    """Optional images of the device submitted with the repair request."""

    ticket = models.ForeignKey(
        RepairTicket, on_delete=models.CASCADE,
        related_name='images'
    )
    image = models.ImageField(
        upload_to='device_images/%Y/%m/',
        help_text='Device photo (max 5MB)'
    )
    caption = models.CharField(max_length=200, blank=True, default='')

    class Meta:
        ordering = ['created_at']
        verbose_name = 'Device Image'
        verbose_name_plural = 'Device Images'

    def __str__(self):
        return f'Image for {self.ticket.ticket_id}'


class TicketStatusLog(models.Model):
    """Audit trail — logs every status change with timestamp, user, and note."""

    ticket = models.ForeignKey(
        RepairTicket, on_delete=models.CASCADE,
        related_name='status_logs'
    )
    old_status = models.CharField(max_length=20, choices=RepairTicket.Status.choices)
    new_status = models.CharField(max_length=20, choices=RepairTicket.Status.choices)
    changed_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL,
        null=True, related_name='status_changes'
    )
    note = models.TextField(help_text='Required note explaining the status change')
    timestamp = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-timestamp']
        verbose_name = 'Status Log'
        verbose_name_plural = 'Status Logs'

    def __str__(self):
        return f'{self.ticket.ticket_id}: {self.old_status} → {self.new_status}'
